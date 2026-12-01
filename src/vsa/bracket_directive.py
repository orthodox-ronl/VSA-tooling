from __future__ import annotations

import re
from typing import Literal, NamedTuple


BRACKET_DIRECTIVE_END = ":]"

_BASE_EHM_VALUES = [
    "/////",
    "////",
    "///",
    "//",
    "/",
    "\\\\\\\\\\",
    "\\\\\\\\",
    "\\\\\\",
    "\\\\",
    "\\",
    "-",
    "~",
]

_HALFTOON_PREFIXES = ["#", "♯", "+", "b", "♭"]

# Valid EHM values for pitch/height-marker directives.
# The empty string represents the neutral marker `[:]`.
# "/\\" is a legacy special case preserved for compatibility.
VALID_EHM_VALUES: set[str] = (
    {"", "/\\"}
    | set(_BASE_EHM_VALUES)
    | {p + b for p in _HALFTOON_PREFIXES for b in _BASE_EHM_VALUES}
)

# Meer dan vijf gestapelde tekens kan niet; grotere sprongen in cijfervorm.
MAX_STACKED_STEPS = 5

# Cijfervorm ``/n`` / ``\\n`` (n >= 1, geen voorloopnul), met optionele prefix.
_DIGIT_EHM_RE = re.compile(r"[#♯+b♭]?(?:/|\\)[1-9][0-9]*")


def canonical_ehm(value: str) -> str:
    """``/3`` -> ``///``; sprongen groter dan 5 en andere EHMs blijven gelijk."""
    if not _DIGIT_EHM_RE.fullmatch(value):
        return value
    start = max(value.find("/"), value.find("\\"))
    steps = int(value[start + 1 :])
    if steps > MAX_STACKED_STEPS:
        return value
    return value[:start] + value[start] * steps


def ehm_prefixes_at(text: str, index: int) -> list[str]:
    """Alle EHMs die op ``index`` in ``text`` beginnen (langste eerst).

    Een cijfer direct achter ``/`` of ``\\`` hoort altijd bij de hoogte, dus
    ``//3`` levert niet ``//`` op.
    """
    found = [
        value
        for value in sorted(VALID_EHM_VALUES - {"", "/\\"}, key=len, reverse=True)
        if text.startswith(value, index)
        and not (
            value[-1] in "/\\"
            and text[index + len(value) : index + len(value) + 1].isdecimal()
        )
    ]
    digit = _DIGIT_EHM_RE.match(text, index)
    if digit:
        found.insert(0, digit.group())
    return found


def ehm_error_hint(modifier: str) -> str | None:
    """Uitleg bij een veelvoorkomende ongeldige hoogteschrijfwijze, of ``None``.

    ``modifier`` is alleen het hoogtedeel (zonder zangelement).
    """
    if re.search(r"(?://|\\\\)[0-9]", modifier):
        return (
            "gestapelde tekens en een cijfer mogen niet gecombineerd worden; "
            "schrijf bijvoorbeeld '///' of '/3'"
        )
    if re.search(r"[/\\]0", modifier):
        return "na '/' of '\\' volgt een getal van 1 of hoger, zonder voorloopnul"
    if re.search(r"/{6,}|\\{6,}", modifier):
        return (
            "hoogstens 5 gestapelde tekens; schrijf een grotere sprong als "
            "cijfer, bijvoorbeeld '/7' of '\\7'"
        )
    return None


BracketDirectiveKind = Literal["pitch_marker", "pitch_transition", "directive"]


class BracketDirective(NamedTuple):
    start: int
    end: int
    body: str
    kind: BracketDirectiveKind = "directive"

    @property
    def source(self) -> str:
        if self.kind == "pitch_transition":
            return "[" + self.body + "]"
        return "[" + self.body + BRACKET_DIRECTIVE_END


def find_bracket_directives(text: str) -> list[BracketDirective]:
    """Find bracket-directives between ``[`` and ``]``.

    Recognizes:

    - hoogte-markeringen ``[<EHM>:]`` (also marker-*shaped* invalid bodies such as
      ``[_:]``, kept as ``kind="directive"`` for existing dispatch callers);
    - toonhoogte-overgangen ``[<EHM>:<EHM>]`` with non-empty rechterzijde.

    Control tokens without ``:`` (e.g. ``[/]``) are intentionally skipped.
    """
    directives: list[BracketDirective] = []
    index = 0

    while index < len(text):
        start = text.find("[", index)
        if start < 0:
            break

        close = text.find("]", start + 1)
        if close < 0:
            index = start + 1
            continue

        inner = text[start + 1 : close]
        end = close + 1

        if inner.endswith(":"):
            body = inner[:-1]
            kind: BracketDirectiveKind = (
                "pitch_marker" if is_valid_ehm(body) else "directive"
            )
            directives.append(
                BracketDirective(start=start, end=end, body=body, kind=kind)
            )
            index = end
            continue

        split = split_pitch_transition_body(inner)
        if split is not None:
            directives.append(
                BracketDirective(
                    start=start,
                    end=end,
                    body=inner,
                    kind="pitch_transition",
                )
            )
            index = end
            continue

        index = start + 1

    return directives


def is_pitch_marker_directive(directive: BracketDirective) -> bool:
    return directive.kind == "pitch_marker" and is_valid_ehm(directive.body)


def is_pitch_transition_directive(directive: BracketDirective) -> bool:
    return directive.kind == "pitch_transition"


def split_pitch_transition_body(body: str) -> tuple[str, str] | None:
    """Return ``(old_ehm, new_ehm)`` for a valid transition body, or ``None``."""
    if ":" not in body or body.endswith(":"):
        return None
    old, _sep, new = body.partition(":")
    if new == "" or ":" in new:
        return None
    if not is_valid_ehm(old) or not is_valid_ehm(new):
        return None
    return old, new


def is_valid_ehm(value: str) -> bool:
    return value in VALID_EHM_VALUES or _DIGIT_EHM_RE.fullmatch(value) is not None


def pitch_marker_bodies(text: str) -> list[str]:
    return [
        directive.body
        for directive in find_bracket_directives(text)
        if is_pitch_marker_directive(directive)
    ]
