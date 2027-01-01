"""Interactieve woordenlijstcontrole van ``syllabify``, één vraag per keer.

Elke keuze wordt meteen in het bestand verwerkt. Daarna wordt het bestand
opnieuw gelezen, zodat wijzigingen die je intussen zelf (bijv. in VSCode) hebt
gemaakt behouden blijven en direct worden meegecontroleerd.
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path

from . import syllable_dict_check as dict_check
from .input_paths import source_id_for_prompt

_TAB_HINT = "overslaan, of verder na je eigen wijziging (eerst opslaan)"


def review_file(
    path: Path,
    *,
    refresh: Callable[[str], str],
    find: Callable[[str], list],
    apply: Callable[[str, list[tuple[str, str]]], str],
    stdin=None,
    stdout=None,
) -> bool:
    """Loop alle onbekende/afwijkende woorden in ``path`` na.

    ``refresh`` syllabificeert de tekst, ``find`` geeft de bevindingen en
    ``apply`` verwerkt een woordvervanging. Retourneert True bij Esc/Ctrl+C.
    """
    stdin = stdin or sys.stdin
    stdout = stdout or sys.stdout
    skipped: set[str] = set()
    header = True

    def read() -> str:
        return path.read_text(encoding="utf-8-sig")

    def write(text: str) -> None:
        newline = "\r\n" if b"\r\n" in path.read_bytes() else "\n"
        path.write_text(text, encoding="utf-8", newline=newline)

    while True:
        text = read()
        try:
            new = refresh(text)
            findings = find(new)
        except Exception as exc:
            print(f"{path}: {exc}", file=stdout)
            print(
                "Herstel dit, sla op en druk [Tab]; [Esc]: stoppen ",
                end="",
                file=stdout,
                flush=True,
            )
            if dict_check._read_prompt_action(stdin, stdout) == dict_check._ACTION_ABORT:
                return True
            continue
        if new != text:
            write(new)

        todo = [
            f
            for f in findings
            if f.code in {dict_check.CODE_MISMATCH, dict_check.CODE_UNKNOWN}
            and f.surface not in skipped
        ]
        if not todo:
            return False
        finding = min(todo, key=lambda f: (f.line, f.column))
        session = dict_check.prompt_dictionary_fixes(
            [finding],
            stdin=stdin,
            stdout=stdout,
            source_id=source_id_for_prompt(path),
            source_path=path,
            header=header,
            tab_hint=_TAB_HINT,
        )
        header = False
        if session.aborted:
            return True
        # Opnieuw lezen: nooit over eigen wijzigingen van de gebruiker schrijven.
        current = read()
        if session.replacements:
            replaced = apply(current, session.replacements)
            if replaced != current:
                write(replaced)
            else:
                skipped.add(finding.surface)
                print(
                    f"`{finding.surface}` niet automatisch te vervangen: pas het "
                    f"zelf aan in {path.name}.",
                    file=stdout,
                )
        elif not session.added_or_updated:
            if current == new:
                skipped.add(finding.surface)
            else:
                print(
                    f"Toch niet overgeslagen: wijziging in {path.name} gezien; verder vanaf "
                    f"regel {finding.line}.",
                    file=stdout,
                )
