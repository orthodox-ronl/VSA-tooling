"""Gedeelde CLI-helpers: bronnen verzamelen en verkeerde invoer weigeren.

Verplaatst uit ``vsa.cli`` (migratieplan stap 10); ``cli`` importeert de namen opnieuw.
"""

from __future__ import annotations

from pathlib import Path

from .cli_messages import emit_cli_error, emit_cli_exception
from .input_paths import InputPathError, collect_cli_sources


def _cli_collect_sources(
    path: Path | str,
    suffixes: tuple[str, ...] | list[str],
) -> list[Path] | None:
    """Bestand, map of catalogus-id → bronlijst; bij fout: stderr + ``None``."""
    try:
        return collect_cli_sources(path, suffixes=suffixes)
    except InputPathError as exc:
        want = ", ".join(sorted({s if str(s).startswith(".") else f".{s}" for s in suffixes}))
        emit_cli_exception(
            exc,
            path=path,
            hint=(
                f"Geef één bestand met extensie {want}, een map met zulke "
                "bestanden, of een catalogus-id "
                "(docs/reference/cli/input-pad.md)."
            ),
        )
        return None


def _cli_resolve_existing(
    path: Path | str,
    *,
    hint: str,
) -> Path | None:
    """G2 korte lookup voor één bestaand pad; bij fout: stderr + ``None``."""
    from .input_paths import resolve_cli_path

    try:
        return resolve_cli_path(path)
    except InputPathError as exc:
        emit_cli_exception(exc, path=path, hint=hint)
        return None


def _collect_paths_unique(
    raw_paths: list[str],
    *,
    suffixes: tuple[str, ...],
) -> list[Path] | None:
    """Meerdere CLI-paden → unieke bronnen (bestand/map/catalogus-id)."""
    files: list[Path] = []
    for raw in raw_paths:
        got = _cli_collect_sources(raw, suffixes=suffixes)
        if got is None:
            return None
        files.extend(got)
    seen: set[Path] = set()
    uniq: list[Path] = []
    for f in files:
        try:
            key = f.resolve()
        except OSError:
            key = f
        if key in seen:
            continue
        seen.add(key)
        uniq.append(f)
    return uniq


def _reject_mscz_use_mscz_street(cmd: str, path: Path | str) -> bool:
    """True = ``.mscz``-bestand geweigerd; stderr wijst naar ``mscz {cmd}``."""
    return _reject_wrong_street_source("mvsa", cmd, path, wrong_suffix=".mscz")


def _reject_wrong_street_source(
    cli: str,
    cmd: str,
    path: Path | str,
    *,
    wrong_suffix: str,
    hint_street: str | None = None,
    hint_cmd: str | None = None,
) -> bool:
    """True = bronbestand met *wrong_suffix* geweigerd; stderr met hint."""
    p = Path(path)
    if not (p.is_file() and p.suffix.lower() == wrong_suffix.lower()):
        return False
    street = hint_street or wrong_suffix.lstrip(".")
    sub = hint_cmd or cmd
    emit_cli_error(
        f"{cli} {cmd} weigert {wrong_suffix}-bestanden.",
        path=p,
        hint=f"Gebruik: {street} {sub} {p}",
    )
    return True


def _reject_non_street_file(
    cli: str,
    cmd: str,
    path: Path | str,
    *,
    allowed: tuple[str, ...],
) -> bool:
    """True = enkel bestand met verkeerde extensie geweigerd."""
    p = Path(path)
    if not p.is_file():
        return False
    suf = p.suffix.lower()
    if suf in {a.lower() for a in allowed}:
        return False
    # Hint: map extensie → straat
    hint_street = {
        ".mscz": "mscz",
        ".mvsa": "mvsa",
        ".vsa": "vsa",
        ".mxl": "mxl",
        ".musicxml": "mxl",
        ".xml": "mxl",
    }.get(suf, "de juiste straat-CLI")
    want = ", ".join(sorted(a.lower() for a in allowed))
    emit_cli_error(
        f"{cli} {cmd} weigert {suf or '(geen extensie)'}; verwacht {want}.",
        path=p,
        hint=f"Gebruik: {hint_street} {cmd} {p}",
    )
    return True


def _cli_reject_multi_single_opts(
    files: list[Path],
    args,
    *attr_names: str,
    output_attr: str = "output",
) -> bool:
    """True = fout (stderr al geschreven). ``-o`` en named attrs alleen bij 1 bron."""
    if len(files) <= 1:
        return False
    if getattr(args, output_attr, None):
        emit_cli_error(
            "-o/--output is alleen toegestaan bij precies één bronbestand.",
            hint="Laat -o weg bij een map; dan komt sibling-output naast elke bron.",
        )
        return True
    for attr in attr_names:
        if getattr(args, attr, None):
            flag = "--" + attr.replace("_", "-")
            emit_cli_error(
                f"{flag} is alleen toegestaan bij precies één bronbestand.",
                hint="Roep het commando per bestand aan, of laat deze vlag weg.",
            )
            return True
    return False
