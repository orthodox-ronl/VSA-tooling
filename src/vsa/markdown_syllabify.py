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


def _prompt_block(path: Path, virtual: str) -> tuple[str, bool]:
    """Op een TTY onbekende/afwijkende woorden vragen. Geeft (tekst, afgebroken)."""
    from .input_paths import source_id_for_prompt
    from .parser import Parser
    from .syllable_dict_check import (
        CODE_MISMATCH,
        CODE_UNKNOWN,
        apply_replacements_to_source,
        find_dictionary_syllable_issues,
        is_interactive_stdin,
        prompt_dictionary_fixes,
    )
    from .vsa_comments import strip_vsa_html_comments_with_offset_map

    if not is_interactive_stdin():
        return virtual, False
    semantic, _ = strip_vsa_html_comments_with_offset_map(virtual)
    try:
        document = Parser(semantic).parse()
    except Exception:
        return virtual, False  # validate erna meldt de syntaxisfout
    findings = [
        f
        for f in find_dictionary_syllable_issues(document, source_text=virtual)
        if f.code in {CODE_MISMATCH, CODE_UNKNOWN}
    ]
    if not findings:
        return virtual, False
    session = prompt_dictionary_fixes(
        findings,
        source_id=source_id_for_prompt(path),
        source_path=path,
    )
    if session.replacements:
        virtual = apply_replacements_to_source(virtual, session.replacements)
    return virtual, session.aborted


def syllabify_markdown(
    path: Path, *, unsyllabify: bool = False, dry_run: bool = False, config=None
) -> int:
    """Syllabify de ``::: vsa``-blokken in ``path`` en controleer ze daarna."""
    from .cli import _print_validation_messages
    from .syllabify import transform_vsa_source
    from .syllable_dict_check import DICT_PROMPT_ABORT_RC, force_noninteractive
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
    aborted = False
    for block in blocks:
        try:
            indices = _body_indices(lines, block)
            virtual = _virtual(lines, indices)
            virtual = transform_vsa_source(virtual, unsyllabify=unsyllabify).text
            if not (unsyllabify or dry_run or aborted):
                virtual, aborted = _prompt_block(path, virtual)
            lines = _merge(lines, indices, virtual)
        except Exception as exc:
            emit_cli_exception(
                exc,
                path=path,
                hint=f"Kijk naar het blok dat op regel {block.start_line} begint.",
            )
            return 1

    changed = [i for i, (a, b) in enumerate(zip(original, lines)) if a != b]
    summary = f"syllabify: {len(blocks)} blok(ken), {len(changed)} regel(s) "
    if dry_run:
        for i in changed:
            print(f"regel {i + 1}: {lines[i]}")
        print(summary + "zouden wijzigen (dry-run)")
        return 0
    if changed:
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
