"""Frontmatter ``taal`` afleiden, invullen en controleren.

Norm: ``docs/formats/taal-en-schrift.md``. Per gezongen woord geldt de
aangegeven taal (``@taal``); zonder aanduiding is Cyrillisch schrift
Kerkslavisch (``ksl``) en Latijns schrift Nederlands (``nl``).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .atomic_io import write_text
from .mvsa_validate import is_lyrics_stem, is_lyrics_lang_code
from .transliterate import has_cyrillic, _is_cyrillic_char
from .yaml_frontmatter import parse_vsa_frontmatter

_TAAL_LINE_RE = re.compile(r"""^[ \t]*@taal[ \t]+["']?([A-Za-z]{2,4})(?:["'][^\r\n]*|[ \t]*)\r?$""", re.M)
_VOLGORDE = ("nl", "ksl")


@dataclass(frozen=True)
class TaalAnalyse:
    """``talen`` in de gezongen tekst en aanduidingen die het schrift tegenspreken."""

    talen: tuple[str, ...]
    tegenspraken: tuple[str, ...]


def _tagged_words(text: str, suffix: str):
    """``(woord, aangegeven taal of None)`` voor alle gezongen tekst."""
    if suffix == ".mvsa":
        from .mvsa_parse import parse_mvsa

        for section in parse_mvsa(text).sections:
            for system in section.systems:
                for marker in (m for m in system.markers if is_lyrics_stem(m)):
                    tag = system.context.taal_for(marker)
                    for measure in system.measures:
                        for position in measure.lyrics.get(marker) or []:
                            for syllable in position.syllables:
                                yield syllable, tag
        return

    from .text_export import plain_text_from_vsa

    _meta, body = parse_vsa_frontmatter(text)
    parts = _TAAL_LINE_RE.split(body)
    tags = [None, *parts[1::2]]
    for tag, chunk in zip(tags, parts[0::2]):
        if not chunk.strip():
            continue
        for word in plain_text_from_vsa(chunk).split():
            yield word, None if tag in (None, "auto") else tag


def analyseer_taal(text: str, suffix: str) -> TaalAnalyse:
    """Welke talen worden gezongen in deze ``.vsa``/``.mvsa``-tekst."""
    talen: list[str] = []
    tegenspraken: list[str] = []
    for word, tag in _tagged_words(text, suffix.lower()):
        cyr = has_cyrillic(word)
        latin = any(c.isalpha() and not _is_cyrillic_char(c) for c in word)
        if not (cyr or latin):
            continue
        low = (tag or "").lower()
        if low and is_lyrics_lang_code(low):
            taal = low
            if (low == "nl" and cyr) or (low == "ksl" and not cyr):
                melding = f"@taal {low} boven «{word}»"
                if melding not in tegenspraken:
                    tegenspraken.append(melding)
        else:
            taal = "ksl" if cyr else "nl"
        if taal not in talen:
            talen.append(taal)
    talen.sort(key=lambda t: _VOLGORDE.index(t) if t in _VOLGORDE else len(_VOLGORDE))
    return TaalAnalyse(tuple(talen), tuple(tegenspraken))


def heeft_taal(text: str) -> bool:
    meta, _body = parse_vsa_frontmatter(text.removeprefix("﻿"))
    return bool(meta.get("taal"))


def _taal_regel(talen: tuple[str, ...]) -> str:
    return f"taal: {talen[0]}" if len(talen) == 1 else f"taal: [{', '.join(talen)}]"


def _met_taal_regel(text: str, regel: str) -> str:
    """Zet ``regel`` in de frontmatter (na ``titel:``), verder niets wijzigen."""
    bom = "﻿" if text.startswith("﻿") else ""
    text = text.removeprefix("﻿")
    nl = "\r\n" if "\r\n" in text else "\n"
    lines = text.split(nl)
    if lines and lines[0] == "---" and "---" in lines[1:]:
        end = lines.index("---", 1)
        kop = lines[1:end]
        leeg = next((i for i, kopregel in enumerate(kop) if kopregel.startswith("taal:")), None)
        if leeg is not None:
            kop[leeg] = regel
        else:
            titel = next(
                (i for i, kopregel in enumerate(kop) if kopregel.startswith(("titel:", "title:"))),
                None,
            )
            plek = 0
            if titel is not None:
                plek = titel + 1
                while plek < len(kop) and kop[plek].startswith((" ", "\t")):
                    plek += 1
            kop.insert(plek, regel)
        return bom + nl.join(["---", *kop, *lines[end:]])
    return bom + nl.join(["---", regel, "---", "", text])


def voeg_taal_toe(text: str, suffix: str) -> str:
    """Tekst met ``taal`` in de frontmatter; ongewijzigd als dat niet kan.

    Voor conversies: een bestaande ``taal`` blijft staan, en een bron die niet
    te lezen is of geen gezongen tekst heeft, blijft zoals hij was (de controle
    meldt dat later).
    """
    try:
        if heeft_taal(text):
            return text
        talen = analyseer_taal(text.removeprefix("﻿"), suffix).talen
    except Exception:  # conversie mag niet stuklopen op de taalafleiding
        return text
    return _met_taal_regel(text, _taal_regel(talen)) if talen else text


@dataclass(frozen=True)
class TaalResultaat:
    status: str  # "ok" | "ingevuld" | "ontbreekt" | "fout"
    melding: str = ""


def verwerk_taal(path: Path, *, check: bool = False, dry_run: bool = False) -> TaalResultaat:
    """Vul (of met ``check``: controleer) ``taal`` van één bronbestand."""
    text = Path(path).read_bytes().decode("utf-8")
    suffix = Path(path).suffix.lower()
    try:
        analyse = analyseer_taal(text.removeprefix("﻿"), suffix)
        aanwezig = heeft_taal(text)
    except Exception as exc:
        return TaalResultaat("fout", f"bron niet te lezen: {exc}")
    if analyse.tegenspraken:
        return TaalResultaat(
            "fout",
            "aanduiding spreekt het schrift tegen: "
            + "; ".join(analyse.tegenspraken[:3]),
        )
    if aanwezig:
        return TaalResultaat("ok")
    if not analyse.talen:
        return TaalResultaat("fout", "taal ontbreekt en is niet af te leiden (geen gezongen tekst)")
    regel = _taal_regel(analyse.talen)
    if check:
        return TaalResultaat("ontbreekt", f"taal ontbreekt (verwacht `{regel}`)")
    if not dry_run:
        write_text(Path(path), _met_taal_regel(text, regel), newline="")
    return TaalResultaat("ingevuld", regel)
