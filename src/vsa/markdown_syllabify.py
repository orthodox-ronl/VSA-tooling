"""``vsa syllabify`` op Markdown: alleen de regels in ``::: vsa``-blokken.

Elk blok wordt bewerkt als een "virtueel" bestand met evenveel regels als de
Markdown: alles buiten het blok (en de ``sleutel: waarde``-regels erin) is leeg.
Zo kloppen de regelnummers in meldingen en blijft de rest van het bestand
letterlijk staan.
"""

from __future__ import annotations

from pathlib import Path

from .block_parser import (
    END_MARKER,
    MarkdownBlock,
    _parse_metadata_line,
    parse_markdown_blocks,
)

MARKDOWN_SUFFIXES = (".md", ".markdown")


def _read(path: Path) -> tuple[list[str], str]:
    """Regels zonder regeleinde, plus het regeleinde van het bestand."""
    raw = path.read_bytes().decode("utf-8")
    newline = "\r\n" if "\r\n" in raw else "\n"
    return raw.replace("\r\n", "\n").split("\n"), newline


def _write(path: Path, lines: list[str], newline: str) -> None:
    path.write_bytes(newline.join(lines).encode("utf-8"))


def _body_indices(lines: list[str], block: MarkdownBlock) -> list[int]:
    """Regelindexen (0-based) met gezongen tekst in dit blok."""
    closing = block.end_line - 1
    if closing >= len(lines) or lines[closing].strip() != END_MARKER:
        raise ValueError(
            f"Het blok dat op regel {block.start_line} begint, wordt niet "
            f"afgesloten. Zet onder het blok een regel met alleen {END_MARKER}"
        )
    return [
        i
        for i in range(block.start_line, closing)
        if _parse_metadata_line(lines[i].strip()) is None
    ]


def _virtual(lines: list[str], indices: list[int]) -> str:
    keep = set(indices)
    return "\n".join(line if i in keep else "" for i, line in enumerate(lines))


def _merge(lines: list[str], indices: list[int], virtual: str) -> list[str]:
    new = virtual.split("\n")
    if len(new) != len(lines):
        raise ValueError("Het aantal regels in het blok veranderde onverwacht.")
    merged = list(lines)
    for i in indices:
        merged[i] = new[i]
    return merged


def vsa_blocks(lines: list[str]) -> list[MarkdownBlock]:
    return [
        b for b in parse_markdown_blocks("\n".join(lines)) if b.kind == "vsa"
    ]


def apply_replacements_to_block(
    path: Path, start_line: int, replacements: list[tuple[str, str]]
) -> bool:
    """Schrijf woordcorrecties in het ``::: vsa``-blok dat op ``start_line`` begint."""
    from .syllable_dict_check import apply_replacements_to_source

    lines, newline = _read(path)
    for block in vsa_blocks(lines):
        if block.start_line != start_line:
            continue
        indices = _body_indices(lines, block)
        virtual = _virtual(lines, indices)
        merged = _merge(
            lines, indices, apply_replacements_to_source(virtual, replacements)
        )
        if merged == lines:
            return False
        _write(path, merged, newline)
        return True
    return False


def _transform_blocks(text: str, *, unsyllabify: bool = False) -> str:
    """Syllabify alle ``::: vsa``-blokken; fout noemt het blok."""
    from .syllabify import transform_vsa_source

    lines = text.split("\n")
    for block in vsa_blocks(lines):
        try:
            indices = _body_indices(lines, block)
            virtual = transform_vsa_source(
                _virtual(lines, indices), unsyllabify=unsyllabify
            ).text
            lines = _merge(lines, indices, virtual)
        except Exception as exc:
            raise ValueError(
                f"Blok dat op regel {block.start_line} begint: {exc}"
            ) from exc
    return "\n".join(lines)


def _block_findings(text: str) -> list:
    """Woordenlijstbevindingen van alle blokken, met regelnummers van het bestand."""
    from .parser import Parser
    from .syllable_dict_check import find_dictionary_syllable_issues
    from .vsa_comments import strip_vsa_html_comments_with_offset_map

    lines = text.split("\n")
    findings: dict[str, object] = {}
    for block in vsa_blocks(lines):
        virtual = _virtual(lines, _body_indices(lines, block))
        semantic, _ = strip_vsa_html_comments_with_offset_map(virtual)
        try:
            document = Parser(semantic).parse()
        except Exception:
            continue  # validate erna meldt de syntaxisfout
        # Het virtuele blok houdt de regelnummers van het bestand aan.
        for finding in find_dictionary_syllable_issues(document, source_text=virtual):
            findings.setdefault(finding.surface, finding)
    return list(findings.values())


def _replace_in_blocks(text: str, replacements: list[tuple[str, str]]) -> str:
    from .syllable_dict_check import apply_replacements_to_source

    lines = text.split("\n")
    for block in vsa_blocks(lines):
        indices = _body_indices(lines, block)
        virtual = apply_replacements_to_source(
            _virtual(lines, indices), replacements
        )
        lines = _merge(lines, indices, virtual)
    return "\n".join(lines)


def syllabify_markdown(
    path: Path, *, unsyllabify: bool = False, dry_run: bool = False, config=None
) -> int:
    """Syllabify de ``::: vsa``-blokken in ``path`` en controleer ze daarna."""
    from .cli import _print_validation_messages
    from .syllabify_review import review_file
    from .syllable_dict_check import (
        DICT_PROMPT_ABORT_RC,
        force_noninteractive,
        is_interactive_stdin,
    )
    from .validation_runner import validate_path
    from .cli_messages import emit_cli_exception

    try:
        lines, newline = _read(path)
        blocks = vsa_blocks(lines)
    except Exception as exc:
        emit_cli_exception(exc, path=path, hint="Controleer de blokmarkeringen.")
        return 1
    if not blocks:
        print("syllabify: geen ::: vsa-blok gevonden; niets gewijzigd")
        return 0

    original = list(lines)
    try:
        lines = _transform_blocks("\n".join(lines), unsyllabify=unsyllabify).split(
            "\n"
        )
    except Exception as exc:
        emit_cli_exception(exc, path=path, hint="Controleer dat blok.")
        return 1

    aborted = False
    if not (unsyllabify or dry_run):
        if lines != original:
            _write(path, lines, newline)
        if is_interactive_stdin():
            aborted = review_file(
                path,
                refresh=_transform_blocks,
                find=_block_findings,
                apply=_replace_in_blocks,
            )
            lines, newline = _read(path)

    changed = [i for i, (a, b) in enumerate(zip(original, lines)) if a != b]
    summary = f"syllabify: {len(blocks)} blok(ken), {len(changed)} regel(s) "
    if dry_run:
        for i in changed:
            print(f"regel {i + 1}: {lines[i]}")
        print(summary + "zouden wijzigen (dry-run)")
        return 0
    if changed and unsyllabify:
        _write(path, lines, newline)
    print(summary + "gewijzigd")
    if aborted:
        print("Afgebroken (Esc/Ctrl+C); wat al gekozen was, is opgeslagen.")
        return DICT_PROMPT_ABORT_RC
    if unsyllabify:
        return 0

    with force_noninteractive():
        result = validate_path(path, config=config, template_check=True)
    if result.messages:
        _print_validation_messages(result.messages, summary=False)
    else:
        print("validate: OK")
    return 0 if result.ok else 1
