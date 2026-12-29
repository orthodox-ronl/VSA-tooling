"""Vangnet op het hoogste niveau: geen Python-traceback voor de beheerder.

Contract: ``docs/specification/error-handling.md``, sectie "Fouten melden aan
de beheerder" (regels F1-F10).

Gebruik in een startpunt::

    def main(argv=None):
        return vangnet.run(lambda: _main(argv), command="mxl", argv=argv)

Deze module importeert niets uit de rest van ``vsa``, zodat het vangnet ook
werkt als een ander onderdeel stuk is.
"""

from __future__ import annotations

import argparse
import contextlib
import os
import re
import sys
import traceback
import zipfile
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TextIO

EXIT_FOUT = 1
EXIT_GEBRUIK = 2
EXIT_AFGEBROKEN = 130

_DIM = "\x1b[2m"
_OPVALLEND = "\x1b[1;36m"
_UIT = "\x1b[0m"


@dataclass
class Melding:
    """Een fout in gewone taal."""

    code: str
    wat: str
    oplossing: str
    pad: str | None = None
    regel: int | None = None
    kolom: int | None = None
    technisch: str = ""


def _env_aan(*namen: str) -> bool:
    return any(
        os.environ.get(naam, "").strip().lower() in {"1", "true", "yes"}
        for naam in namen
    )


def _kleur_mag(stream: TextIO) -> bool:
    """Kleur alleen op een echte terminal; niet in logbestanden of CI."""
    if os.environ.get("NO_COLOR") or os.environ.get("CI"):
        return False
    try:
        if not stream.isatty():
            return False
    except (AttributeError, ValueError):
        return False
    if os.name == "nt":
        # Zet ANSI-kleuren aan; lukt dat niet, dan zonder kleur.
        try:
            import ctypes

            kernel32 = ctypes.windll.kernel32
            handle = kernel32.GetStdHandle(-12)  # stderr
            mode = ctypes.c_uint32()
            if not kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
                return False
            return bool(kernel32.SetConsoleMode(handle, mode.value | 0x0004))
        except (AttributeError, OSError):
            return False
    return True


def _splits_pad(tekst: str) -> tuple[str, str]:
    """Verdeel in (voorste deel, kort pad).

    Kort pad: in de catalogus ten opzichte van ``content-source/catalogus``,
    elders in ``content-source`` ten opzichte van ``content-source``, en
    daarbuiten de bestandsnaam.
    """
    match = re.search(r"content-source[\\/](?:catalogus[\\/])?", tekst)
    if match and match.end() < len(tekst):
        return tekst[: match.end()], tekst[match.end() :]
    grens = max(tekst.rfind("/"), tekst.rfind("\\"))
    return tekst[: grens + 1], tekst[grens + 1 :]


def toon_pad(
    pad: str | Path,
    regel: int | None = None,
    kolom: int | None = None,
    *,
    kleur: bool = False,
) -> str:
    """Aanklikbaar ``pad:regel:kolom``; het korte deel valt op bij kleur.

    Het pad blijft volledig (vanaf de werkmap), zodat de terminal het kan
    openen. Alleen de kleur verschilt tussen het voorste en het korte deel.
    """
    p = Path(pad)
    try:
        tekst = str(p.resolve().relative_to(Path.cwd().resolve()))
    except (ValueError, OSError):
        tekst = str(p)
    plaats = ""
    if regel is not None:
        plaats = f":{regel}" if kolom is None else f":{regel}:{kolom}"
    if not kleur:
        return tekst + plaats
    voor, kort = _splits_pad(tekst)
    begin = f"{_DIM}{voor}{_UIT}" if voor else ""
    return f"{begin}{_OPVALLEND}{kort}{plaats}{_UIT}"


def _pad_uit_argumenten(argv: Sequence[str]) -> str | None:
    """Het bestand uit het commando, alleen als dat ondubbelzinnig is."""
    bestanden = [a for a in argv if not a.startswith("-") and os.path.isfile(a)]
    return bestanden[0] if len(bestanden) == 1 else None


def beschrijf(exc: BaseException, *, command: str, argv: Sequence[str]) -> Melding:
    """Vertaal een niet opgevangen fout naar een melding in gewone taal."""
    technisch = f"{type(exc).__name__}: {exc}"
    bestand = getattr(exc, "filename", None)
    pad = str(bestand) if isinstance(bestand, (str, os.PathLike)) else None
    pad = pad or _pad_uit_argumenten(argv)

    if isinstance(exc, UnicodeDecodeError):
        voor = bytes(exc.object[: exc.start])
        return Melding(
            code="VSA-TOOL-CODERING",
            wat="Het bestand is niet opgeslagen als UTF-8-tekst en kan niet gelezen worden.",
            oplossing=(
                "Open het bestand in VS Code, klik rechtsonder op de naam van de "
                "tekencodering, kies 'Save with Encoding' en daarna 'UTF-8'."
            ),
            pad=pad,
            regel=voor.count(b"\n") + 1,
            kolom=len(voor) - voor.rfind(b"\n"),
            technisch=technisch,
        )
    if isinstance(exc, zipfile.BadZipFile):
        return Melding(
            code="VSA-TOOL-ARCHIEF",
            wat="Het bestand is beschadigd of is geen echt .mxl- of .mscz-bestand.",
            oplossing=(
                "Open het in MuseScore. Lukt dat niet, haal dan een eerdere versie "
                "terug of maak het bestand opnieuw."
            ),
            pad=pad,
            technisch=technisch,
        )
    if isinstance(exc, FileNotFoundError):
        return Melding(
            code="VSA-TOOL-NIET-GEVONDEN",
            wat=(
                f"'{command}' kon een bestand, map of programma niet vinden dat nodig is."
                + ("" if bestand else f" Niet gevonden: {exc}")
            ),
            oplossing="Controleer de naam en of je in de juiste map staat.",
            pad=pad,
            technisch=technisch,
        )
    if isinstance(exc, PermissionError):
        return Melding(
            code="VSA-TOOL-GEEN-TOEGANG",
            wat="Het bestand kan niet gelezen of geschreven worden (geen toegang).",
            oplossing=(
                "Sluit het bestand in andere programma's (bijvoorbeeld MuseScore of "
                "een PDF-lezer) en probeer het opnieuw."
            ),
            pad=pad,
            technisch=technisch,
        )
    if isinstance(exc, OSError):
        return Melding(
            code="VSA-TOOL-BESTAND",
            wat="Lezen of schrijven van een bestand is mislukt.",
            oplossing=(
                "Controleer of de schijf niet vol is en of het bestand niet open "
                "staat, en probeer het opnieuw."
            ),
            pad=pad,
            technisch=technisch,
        )
    return Melding(
        code="VSA-TOOL-ONVERWACHT",
        wat=f"'{command}' is gestopt door een onverwachte fout in het programma.",
        oplossing=(
            "Controleer het bestand uit het commando. Blijft de fout, stuur dan de "
            "uitvoer met --verbose naar een ontwikkelaar (of zet VSA_TRACE=1 voor "
            "alle technische details)."
        ),
        pad=pad,
        technisch=technisch,
    )


def formatteer(melding: Melding, *, verbose: bool = False, kleur: bool = False) -> str:
    """Compacte vorm: plaats en code, wat, oplossing (F1-F5)."""
    if melding.pad:
        plaats = toon_pad(melding.pad, melding.regel, melding.kolom, kleur=kleur)
        regels = [f"{plaats}: {melding.code}"]
    else:
        regels = [melding.code]
    regels.append(f"  {melding.wat}")
    regels.append(f"  Oplossing: {melding.oplossing}")
    if verbose and melding.technisch:
        regels.append(f"  Technisch: {melding.technisch}")
    return "\n".join(regels)


_ARGPARSE_VERTALINGEN: tuple[tuple[str, str], ...] = (
    (r"unrecognized arguments: (.*)", r"Onbekende optie of extra argument: \1"),
    (r"the following arguments are required: (.*)", r"Er ontbreekt: \1"),
    (
        r"argument (.*?): invalid choice: (.*?) \(choose from (.*)\)",
        r"Ongeldige keuze \2 bij \1. Kies uit: \3",
    ),
    (r"argument (.*?): expected .*argument.*", r"Na \1 hoort een waarde."),
    (r"argument (.*?): not allowed with argument (.*)", r"\1 kan niet samen met \2."),
    (r"one of the arguments (.*) is required", r"Geef een van deze opties: \1"),
    (r"argument (.*?): invalid .*value: (.*)", r"Ongeldige waarde \2 bij \1."),
)


def vertaal_argparse(bericht: str) -> str:
    for patroon, vervanging in _ARGPARSE_VERTALINGEN:
        match = re.fullmatch(patroon, bericht)
        if match:
            return match.expand(vervanging)
    return f"Het commando klopt niet ({bericht})."


def _argparse_fout(parser: argparse.ArgumentParser, bericht: str) -> None:
    print(
        "VSA-TOOL-COMMANDO\n"
        f"  {vertaal_argparse(bericht)}\n"
        f"  Oplossing: bekijk de mogelijkheden met: {parser.prog} -h",
        file=sys.stderr,
    )
    raise SystemExit(EXIT_GEBRUIK)


@contextlib.contextmanager
def _nederlandse_commandofouten():
    """Laat argparse tijdelijk in het Nederlands klagen (F9)."""
    oud = argparse.ArgumentParser.error
    argparse.ArgumentParser.error = _argparse_fout
    try:
        yield
    finally:
        argparse.ArgumentParser.error = oud


def meld(exc: BaseException, *, command: str, argv: Sequence[str]) -> int:
    """Schrijf de melding voor een niet opgevangen fout; geef de exitcode."""
    if _env_aan("VSA_TRACE", "BIEB_TRACE"):
        traceback.print_exception(exc)
    verbose = "--verbose" in argv or _env_aan("VSA_VERBOSE")
    melding = beschrijf(exc, command=command, argv=argv)
    print(
        formatteer(melding, verbose=verbose, kleur=_kleur_mag(sys.stderr)),
        file=sys.stderr,
    )
    return EXIT_FOUT


def run(
    handler: Callable[[], int | None],
    *,
    command: str,
    argv: Sequence[str] | None = None,
) -> int:
    """Voer ``handler`` uit zonder dat een traceback bij de beheerder komt.

    ``SystemExit`` (bijvoorbeeld na ``-h``) gaat ongewijzigd door.
    """
    argumenten = list(sys.argv[1:] if argv is None else argv)
    try:
        with _nederlandse_commandofouten():
            return int(handler() or 0)
    except KeyboardInterrupt:
        print(
            "\nAfgebroken met Ctrl+C. Wat nog niet klaar was, is niet af: "
            "draai het commando opnieuw.",
            file=sys.stderr,
        )
        return EXIT_AFGEBROKEN
    except Exception as exc:  # noqa: BLE001 - dit is het vangnet
        return meld(exc, command=command, argv=argumenten)
