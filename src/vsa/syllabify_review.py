"""Interactieve woordenlijstcontrole van ``syllabify``, één vraag per keer.

Elke keuze wordt meteen in het bestand verwerkt. Daarna wordt het bestand
opnieuw gelezen, zodat wijzigingen die je intussen zelf (bijv. in VSCode) hebt
gemaakt behouden blijven en direct worden meegecontroleerd.
"""

from __future__ import annotations

import re
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from . import syllable_dict_check as dict_check
from .input_paths import source_id_for_prompt

_TAB_HINT = "overslaan, of verder na je eigen wijziging (eerst opslaan)"

# Een token dat op een melisma-ELM eindigt (``~&~``, ``.&.``, ``_&_``) ...
_MELISMA_WORD = re.compile(r"(?<![^\s(|])([^\W\d_](?:[^\s()|]*[^\W\d_])?)[~_.]*&[&~_.]*(?=\s)")
# ... en het woord erachter, ook achter een maatstreep of een ``(``.
_NEXT_WORD = re.compile(r"[\s|]*\(?[ \t]*(?=([^\W\d_][^\s()|]*))")


@dataclass(frozen=True)
class Join:
    """Twee stukken tekst die samen één woord uit de lijst vormen."""

    head: str
    tail: str
    offset: int  # positie in de tekst waar het streepje moet komen
    line: int
    column: int


def _core(token: str) -> str:
    return re.sub(r"[~&_.,;:!?'\"’”]", "", token).strip("-")


def find_split_words(text: str) -> list[Join]:
    """Woorden die door een melisma zonder koppelstreep in tweeën staan."""
    joins: list[Join] = []
    position = 0
    for number, line in enumerate(text.splitlines(keepends=True), start=1):
        if re.match(r"\s*L\d*\+?:", line):
            for match in _MELISMA_WORD.finditer(line):
                follow = _NEXT_WORD.match(line, match.end())
                if not follow:
                    continue
                head, tail = _core(match.group(1)), _core(follow.group(1))
                # Een hoofdletter midden in een woord bestaat niet.
                if not head or not tail or not tail[0].islower():
                    continue
                word = f"{head}-{tail}"
                dict_check.activate_concrete_lyrics_lang(
                    dict_check.lyrics_lang_for_core(word)
                )
                if dict_check.canonical_syllable_form(word) is None:
                    continue
                joins.append(
                    Join(
                        head,
                        tail,
                        position + follow.start(1),
                        number,
                        follow.start(1) + 1,
                    )
                )
        position += len(line)
    return joins


def _ask_join(path: Path, join: Join, stdin, stdout) -> str:
    print(
        f"{path}:{join.line}:{join.column}: `{join.head}` en `{join.tail}` "
        f"lijken samen één woord: `{join.head}-{join.tail}`.",
        file=stdout,
    )
    print(
        f"[Enter/Spatie]: streepje invoegen, [Tab]: {_TAB_HINT}, [Esc]: stoppen ",
        end="",
        file=stdout,
        flush=True,
    )
    return dict_check._read_prompt_action(stdin, stdout)


def review_file(
    path: Path,
    *,
    refresh: Callable[[str], str],
    find: Callable[[str], list],
    apply: Callable[[str, list[tuple[str, str]]], str],
    joins: Callable[[str], list[Join]] | None = None,
    stdin=None,
    stdout=None,
) -> bool:
    """Loop alle onbekende/afwijkende woorden in ``path`` na.

    ``refresh`` syllabificeert de tekst, ``find`` geeft de bevindingen en
    ``apply`` verwerkt een woordvervanging. ``joins`` vindt woorden die in
    tweeën staan; die vraag komt eerst. Retourneert True bij Esc/Ctrl+C.
    """
    stdin = stdin or sys.stdin
    stdout = stdout or sys.stdout
    skipped: set = set()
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

        split = [
            j for j in (joins(new) if joins else []) if (j.head, j.tail) not in skipped
        ]
        if split:
            join = split[0]
            answer = _ask_join(path, join, stdin, stdout)
            if answer == dict_check._ACTION_ABORT:
                return True
            current = read()
            if current != new:
                continue  # eerst de eigen wijziging controleren
            if answer == "":
                write(current[: join.offset] + "-" + current[join.offset :])
            else:
                skipped.add((join.head, join.tail))
            continue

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
