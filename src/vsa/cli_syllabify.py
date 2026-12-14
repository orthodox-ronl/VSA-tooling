"""CLI-handlers voor syllabify (vsa en mvsa), met de woordenlijstinstelling.

Verplaatst uit ``vsa.cli`` (migratieplan stap 10); ``cli`` importeert de namen opnieuw.
"""

from __future__ import annotations

import sys
from pathlib import Path

from .cli_gedeeld import _cli_collect_sources
from .cli_messages import (
    emit_cli_error,
    emit_cli_exception,
    path_label,
)
from .config import load_config
from .markdown_syllabify import MARKDOWN_SUFFIXES, syllabify_markdown
from .parser import Parser
from .syllabify import (
    normalize_output_extension,
    output_path_for,
    transform_vsa_source,
)
from .yaml_frontmatter import parse_vsa_frontmatter


def _resolve_config_arg(explicit: str | None) -> str | None:
    """Expliciete ``--config``, anders ``vsa.toml`` in de werkmap indien aanwezig."""
    if explicit:
        return explicit
    candidate = Path.cwd() / "vsa.toml"
    return str(candidate) if candidate.is_file() else None


def _apply_syllable_dictionary_setting(args, config) -> None:
    from .syllable_dictionary import apply_syllable_dictionary_from_config

    apply_syllable_dictionary_from_config(
        cli_path=getattr(args, "syllable_dictionary", None),
        lang=getattr(args, "lyrics_lang", None) or "auto",
        config_value=config.syllabificatie.dictionary,
        config_dir=config.config_dir,
    )


def _syllabify_file_status(*, changed: bool, replacements: int, verb: str) -> str:
    if not changed:
        return "geen wijzigingen"
    if replacements > 0:
        return f"{replacements} lettergreepstreepje(s) {verb}"
    return "tekst gewijzigd (geen streepjes erbij)"


def _syllabify_run_summary(
    *,
    label: str,
    n_files: int,
    n_unchanged: int,
    n_hyphen_files: int,
    n_hyphen_total: int,
    n_other_files: int,
    verb: str,
    dry_run: bool,
) -> str:
    parts = [f"{label}: {n_files} bestand(en)"]
    if n_hyphen_files:
        parts.append(
            f"{n_hyphen_files} met streepjes {verb} ({n_hyphen_total}×)"
        )
    if n_other_files:
        parts.append(f"{n_other_files} met andere tekstwijziging")
    if n_unchanged:
        parts.append(f"{n_unchanged} ongewijzigd")
    if n_files and not (n_hyphen_files or n_other_files or n_unchanged):
        parts.append("geen verwerkte bestanden")
    text = " — ".join(parts) if len(parts) == 1 else (
        f"{parts[0]} — " + ", ".join(parts[1:])
    )
    if dry_run:
        text += " (dry-run)"
    return text


def _cmd_syllabify(args) -> int:
    source_path = Path(args.path)
    if args.extension and args.in_place:
        emit_cli_error(
            "Gebruik --in-place of --extension, niet beide.",
            hint="Zonder --extension schrijft syllabify standaard in-place.",
        )
        return 1

    extension: str | None = None
    if args.extension is not None:
        try:
            extension = normalize_output_extension(args.extension)
        except ValueError as exc:
            emit_cli_exception(
                exc,
                hint="Geef een extensie zoals .syll.vsa; zie vsa syllabify -h.",
            )
            return 1

    # Uniform met kuiser/zoektekst: default schrijven; --dry-run = preview.
    dry_run = bool(args.dry_run)
    verbose = bool(getattr(args, "verbose", False))

    if source_path.suffix.lower() in MARKDOWN_SUFFIXES and source_path.is_file():
        if extension is not None:
            emit_cli_error(
                "--extension werkt niet bij een Markdown-bestand.",
                path=source_path,
                hint="Zonder --extension worden de ::: vsa-blokken aangepast.",
            )
            return 1
        return syllabify_markdown(
            source_path,
            unsyllabify=args.unsyllabify,
            dry_run=dry_run,
            config=load_config(_resolve_config_arg(getattr(args, "config", None))),
        )

    files = _cli_collect_sources(args.path, (".vsa",))
    if files is None:
        return 1

    multi = len(files) > 1 or source_path.is_dir()
    any_error = False
    verb = "verwijderd" if args.unsyllabify else "toegevoegd"
    n_files = 0
    n_unchanged = 0
    n_hyphen_files = 0
    n_hyphen_total = 0
    n_other_files = 0

    for file_path in files:
        try:
            target = output_path_for(file_path, extension)
        except ValueError as exc:
            emit_cli_exception(exc, path=file_path)
            any_error = True
            continue

        if extension is not None and file_path.name.lower().endswith(extension.lower()):
            emit_cli_error(
                f"Overgeslagen: bestandsnaam eindigt al op {extension}.",
                path=file_path,
                hint="Kies een andere --extension of hernoem het bronbestand.",
            )
            continue

        original = file_path.read_text(encoding="utf-8")
        try:
            result = transform_vsa_source(original, unsyllabify=args.unsyllabify)
        except Exception as exc:
            emit_cli_exception(
                exc,
                path=file_path,
                hint="Controleer de VSA-notatie met: vsa validate <pad>",
            )
            any_error = True
            continue

        if not args.unsyllabify:
            from .syllabify import SyllabifyResult

            dict_rc, gated_text = _syllabify_dictionary_gate(
                file_path, result.text
            )
            if gated_text != result.text:
                result = SyllabifyResult(
                    text=gated_text,
                    changed=True,
                    replacements=result.replacements,
                )
            if dict_rc == 2:
                return 2
            # Schrijf eventuele TTY-correcties ook als er nog fouten resten.
            if dict_rc != 0:
                if not dry_run and result.changed:
                    target.write_text(result.text, encoding="utf-8")
                any_error = True
                continue

        n_files += 1
        if not result.changed:
            n_unchanged += 1
        elif result.replacements > 0:
            n_hyphen_files += 1
            n_hyphen_total += result.replacements
        else:
            n_other_files += 1

        status = _syllabify_file_status(
            changed=result.changed,
            replacements=result.replacements,
            verb=verb,
        )

        if dry_run:
            if multi:
                if verbose:
                    print(f"{path_label(file_path)} -> {path_label(target)}: {status} (dry-run)")
            else:
                sys.stdout.write(result.text)
                if not result.text.endswith("\n"):
                    sys.stdout.write("\n")
                if verbose:
                    print(
                        f"(dry-run — {status}; bestand niet geschreven)",
                        file=sys.stderr,
                    )
            continue

        if result.changed or target != file_path:
            target.write_text(result.text, encoding="utf-8")
        if verbose:
            if target == file_path:
                print(f"{path_label(file_path)}: {status}")
            else:
                print(f"{path_label(file_path)} -> {path_label(target)}: {status}")

    print(
        _syllabify_run_summary(
            label="syllabify",
            n_files=n_files,
            n_unchanged=n_unchanged,
            n_hyphen_files=n_hyphen_files,
            n_hyphen_total=n_hyphen_total,
            n_other_files=n_other_files,
            verb=verb,
            dry_run=dry_run,
        ),
        file=sys.stderr if (dry_run and not multi) else sys.stdout,
    )
    return 1 if any_error else 0


def _syllabify_dictionary_gate(
    file_path: Path, source_text: str
) -> tuple[int, str]:
    """Dictionary-check; op TTY corrigeren (bron + lijst). Retourneert (rc, tekst)."""
    from .syllable_dict_check import (
        CODE_MISMATCH,
        CODE_UNKNOWN,
        apply_replacements_to_source,
        find_dictionary_syllable_issues,
        is_interactive_stdin,
        prompt_dictionary_fixes,
    )
    from .vsa_comments import strip_vsa_html_comments_with_offset_map

    _fm, body = parse_vsa_frontmatter(source_text)
    body, _ = strip_vsa_html_comments_with_offset_map(body)
    try:
        document = Parser(body).parse()
    except Exception as exc:
        emit_cli_exception(
            exc,
            path=file_path,
            hint="Controleer de VSA-notatie met: vsa validate <pad>",
        )
        return 1, source_text

    # Locate in volledig bestand (incl. frontmatter) voor klikbare regelnummers.
    findings = find_dictionary_syllable_issues(
        document, source_text=source_text
    )
    if is_interactive_stdin():
        actionable = [
            f for f in findings if f.code in {CODE_MISMATCH, CODE_UNKNOWN}
        ]
        if actionable:
            from .input_paths import source_id_for_prompt

            session = prompt_dictionary_fixes(
                actionable,
                source_id=source_id_for_prompt(file_path),
                source_path=file_path,
            )
            if session.replacements:
                source_text = apply_replacements_to_source(
                    source_text, session.replacements
                )
                _fm2, body = parse_vsa_frontmatter(source_text)
                body, _ = strip_vsa_html_comments_with_offset_map(body)
                try:
                    document = Parser(body).parse()
                except Exception:
                    pass
                findings = find_dictionary_syllable_issues(
                    document, source_text=source_text
                )
            else:
                findings = find_dictionary_syllable_issues(
                    document, source_text=source_text
                )
            if session.aborted:
                from .syllable_dict_check import DICT_PROMPT_ABORT_RC

                emit_cli_error(
                    "Interactieve syllable-dictionary-check afgebroken "
                    "(Esc/Ctrl+C).",
                    path=file_path,
                    hint="Herstart syllabify/validate om verder te gaan.",
                )
                return DICT_PROMPT_ABORT_RC, source_text

    hard = [f for f in findings if f.code in {CODE_MISMATCH, CODE_UNKNOWN}]
    if not hard:
        return 0, source_text
    for finding in hard:
        emit_cli_error(
            finding.message_nl,
            path=file_path,
            hint=finding.hint_nl,
        )
    return 1, source_text


def _cmd_mvsa_syllabify(args) -> int:
    from .mvsa_syllabify import (
        MvsaSyllabifyError,
        mvsa_output_path_for,
        normalize_mvsa_output_extension,
        syllabify_mvsa_text,
    )

    config = load_config(_resolve_config_arg(getattr(args, "config", None)))
    _apply_syllable_dictionary_setting(args, config)

    source_path = Path(args.path)
    if args.extension and args.in_place:
        emit_cli_error(
            "Gebruik --in-place of --extension, niet beide.",
            hint="Zonder --extension schrijft syllabify standaard in-place.",
        )
        return 1

    extension: str | None = None
    if args.extension is not None:
        try:
            extension = normalize_mvsa_output_extension(args.extension)
        except ValueError as exc:
            emit_cli_exception(
                exc,
                hint="Geef een extensie zoals .syl.mvsa; zie mvsa syllabify -h.",
            )
            return 1

    # Uniform met kuiser/zoektekst: default schrijven; --dry-run = preview.
    dry_run = bool(args.dry_run)
    verbose = bool(getattr(args, "verbose", False))

    files = _cli_collect_sources(args.path, (".mvsa",))
    if files is None:
        return 1

    multi = len(files) > 1 or source_path.is_dir()
    any_error = False
    verb = "verwijderd" if args.unsyllabify else "toegevoegd"
    n_files = 0
    n_unchanged = 0
    n_hyphen_files = 0
    n_hyphen_total = 0
    n_other_files = 0

    for file_path in files:
        try:
            target = mvsa_output_path_for(file_path, extension)
        except ValueError as exc:
            emit_cli_exception(exc, path=file_path)
            any_error = True
            continue

        if extension is not None and file_path.name.lower().endswith(
            extension.lower()
        ):
            emit_cli_error(
                f"Overgeslagen: bestandsnaam eindigt al op {extension}.",
                path=file_path,
                hint="Kies een andere --extension of hernoem het bronbestand.",
            )
            continue

        original = file_path.read_text(encoding="utf-8-sig")
        try:
            result = syllabify_mvsa_text(
                original,
                unsyllabify=args.unsyllabify,
                align=not args.no_align,
            )
        except MvsaSyllabifyError as exc:
            emit_cli_exception(
                exc,
                path=file_path,
                hint="Controleer de .mvsa met: mvsa validate <pad>",
            )
            any_error = True
            continue
        except Exception as exc:
            emit_cli_exception(
                exc,
                path=file_path,
                hint="Controleer de .mvsa met: mvsa validate <pad>",
            )
            any_error = True
            continue

        if not args.unsyllabify:
            dict_rc, gated_text = _mvsa_syllabify_dictionary_gate(
                file_path, result.text
            )
            if gated_text != result.text:
                from .mvsa_syllabify import MvsaSyllabifyResult

                result = MvsaSyllabifyResult(
                    text=gated_text,
                    changed=True,
                    replacements=result.replacements,
                )
            if dict_rc == 2:
                return 2
            # Schrijf eventuele TTY-correcties ook als er nog fouten resten
            # (zelfde gedrag als ``vsa syllabify``).
            if dict_rc != 0:
                if not dry_run and result.changed:
                    target.write_text(
                        result.text, encoding="utf-8", newline="\n"
                    )
                any_error = True
                continue

        n_files += 1
        if not result.changed:
            n_unchanged += 1
        elif result.replacements > 0:
            n_hyphen_files += 1
            n_hyphen_total += result.replacements
        else:
            n_other_files += 1

        status = _syllabify_file_status(
            changed=result.changed,
            replacements=result.replacements,
            verb=verb,
        )

        if dry_run:
            if multi:
                if verbose:
                    print(f"{path_label(file_path)} -> {path_label(target)}: {status} (dry-run)")
            else:
                sys.stdout.write(result.text)
                if not result.text.endswith("\n"):
                    sys.stdout.write("\n")
                if verbose:
                    print(
                        f"(dry-run — {status}; bestand niet geschreven)",
                        file=sys.stderr,
                    )
            continue

        if result.changed or target != file_path:
            target.write_text(result.text, encoding="utf-8", newline="\n")
        if verbose:
            if target == file_path:
                print(f"{path_label(file_path)}: {status}")
            else:
                print(f"{path_label(file_path)} -> {path_label(target)}: {status}")

    print(
        _syllabify_run_summary(
            label="mvsa syllabify",
            n_files=n_files,
            n_unchanged=n_unchanged,
            n_hyphen_files=n_hyphen_files,
            n_hyphen_total=n_hyphen_total,
            n_other_files=n_other_files,
            verb=verb,
            dry_run=dry_run,
        ),
        file=sys.stderr if (dry_run and not multi) else sys.stdout,
    )
    return 1 if any_error else 0


def _mvsa_syllabify_dictionary_gate(
    file_path: Path, source_text: str
) -> tuple[int, str]:
    """Dictionary-check op .mvsa L-lyrics; op TTY corrigeren.

    Bij Esc/Ctrl+C: rc=2 en de tekst van vóór de gate (geen partial write).
    """
    from .syllable_dict_check import (
        CODE_MISMATCH,
        CODE_UNKNOWN,
        apply_replacements_to_source,
        find_mvsa_dictionary_syllable_issues,
        is_interactive_stdin,
        prompt_dictionary_fixes,
    )

    findings = find_mvsa_dictionary_syllable_issues(source_text)
    text = source_text
    if is_interactive_stdin():
        actionable = [
            f for f in findings if f.code in {CODE_MISMATCH, CODE_UNKNOWN}
        ]
        if actionable:
            from .input_paths import source_id_for_prompt

            prompt = prompt_dictionary_fixes(
                actionable,
                source_id=source_id_for_prompt(file_path),
                source_path=file_path,
            )
            if prompt.aborted:
                from .syllable_dict_check import DICT_PROMPT_ABORT_RC

                emit_cli_error(
                    "Interactieve syllable-dictionary-check afgebroken "
                    "(Esc/Ctrl+C).",
                    path=file_path,
                    hint="Herstart syllabify/validate om verder te gaan.",
                )
                # Geen partial L/stem-wijzigingen teruggeven.
                return DICT_PROMPT_ABORT_RC, source_text
            if prompt.replacements:
                text = apply_replacements_to_source(text, prompt.replacements)
            # Altijd her-scannen: ``=``/``+`` wijzigt de lijst zonder replacements
            # (zelfde als ``vsa syllabify``).
            findings = find_mvsa_dictionary_syllable_issues(text)

    # Na TTY: her-scan toont alleen nog openstaande findings (geen echo van
    # net met ``=``/Enter afgehandelde vragen). Zonder TTY: zelfde lijst.
    remaining = [
        f for f in findings if f.code in {CODE_MISMATCH, CODE_UNKNOWN}
    ]
    for finding in remaining:
        print(
            f"{file_path}:{finding.line}:{finding.column}: "
            f"{finding.code}: {finding.message_nl}",
            file=sys.stderr,
        )
        if finding.hint_nl:
            print(f"  hint: {finding.hint_nl}", file=sys.stderr)
    # Zelfde mildheid als mvsa validate: dictionary is warning, geen hard fail.
    return 0, text
