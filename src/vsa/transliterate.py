"""Bidirectionele hulptekst: kerkslavisch ↔ Latijn / Nederlands ↔ Cyrillisch.

Parochieschema (``scheme=\"parochie\"``): uitspraakweergave voor meezingen,
geen wetenschappelijke ISO-transcriptie. Roundtrip letter-voor-letter is
geen doel.

Bevroren keuzes (expert-review + K&K): zie
``docs/plans/transliteraties-keuzes.md``.
"""

from __future__ import annotations

import re
from dataclasses import replace
from pathlib import Path
from typing import Literal

Direction = Literal["ksl_to_latin", "nl_to_cyrillic"]
Scheme = Literal["parochie"]
# SVG/CLI-filter naar het schrift van de transliteratie; both = beide.
TranslitModus = Literal["latn", "cyrl", "both"]


def normalize_translit_modus(modus: str | None) -> TranslitModus:
    """Normaliseer CLI/SVG-modus; ``None``/leeg → ``both``."""
    if modus is None:
        return "both"
    low = str(modus).strip().lower()
    if not low or low == "both":
        return "both"
    if low in ("latn", "cyrl"):
        return low  # type: ignore[return-value]
    raise ValueError(
        f"onbekende translit-modus {modus!r}; verwacht latn, cyrl of both"
    )


def modus_allows_direction(
    modus: str | None, direction: Direction | None
) -> bool:
    """Of deze modus de omzettingsrichting mag tonen (vorm A / lyric 2)."""
    if direction is None:
        return False
    m = normalize_translit_modus(modus)
    if m == "both":
        return True
    if m == "latn":
        return direction == "ksl_to_latin"
    return direction == "nl_to_cyrillic"

# Cyrillisch → Latijn: basisletters (``е``/``ь``/``ий`` via context in renderer).
_KSL_TO_LATIN: dict[str, str] = {
    "а": "a",
    "б": "b",
    "в": "v",
    "г": "g",
    "д": "d",
    "ё": "jo",
    "ж": "zj",
    "з": "z",
    "и": "i",
    "й": "j",
    "к": "k",
    "л": "l",
    "м": "m",
    "н": "n",
    "о": "o",
    "п": "p",
    "р": "r",
    "с": "s",
    "т": "t",
    "у": "oe",
    "ф": "f",
    "х": "ch",
    "ц": "ts",
    "ч": "tsj",
    "ш": "sj",
    "щ": "sjtsj",
    "ъ": "",
    "ы": "y",
    "э": "e",
    "ю": "joe",
    "я": "ja",
    "ѣ": "ie",
    "і": "i",
    "ї": "ji",
    "ѳ": "f",
    "ѵ": "i",
    "ѧ": "ja",
    "ѫ": "oe",
    "ѭ": "joe",
    "ѩ": "ja",
    "ѹ": "oe",
    "ѡ": "o",
    "ѥ": "je",
    "ѯ": "ks",
    "ѱ": "ps",
    "ѻ": "o",
    "ѽ": "o",
    "ѿ": "ot",
    "ҁ": "",
    "҂": "",
}

# Medeklinkers waar ``е`` als gewone ``e`` blijft (geen ``je``).
_KSL_E_PLAIN_AFTER = frozenset("цгжшщч")
# Medeklinkers waar ``е`` als ``je`` (nynje, Djevo, …). Geen ``м``/``т``:
# ``Мене``/``Мне`` via overrides; ``Христе`` blijft Christe; ``смерт`` geen smjert.
_KSL_E_JE_AFTER = frozenset("ндл")

# Vaste overrides (lowercase key → canonieke Latijnse vorm, bron-hoofdletter later).
_KSL_OVERRIDES: dict[str, str] = {
    "ныне": "nynje",
    "дево": "djevo",
    "марие": "marieje",
    "трисвятое": "trisvjatoje",
    "воскресе": "voskresje",
    "господь": "gospod'",
    "крепкий": "krepkiej",
    "божий": "bozjiej",
    "аминь": "amin'",
    "иисусе": "iesusje",
    "иисус": "iesus",
    "иисуса": "iesusa",
    "иисусу": "iesusoe",
    "иисусом": "iesusom",
    "величаем": "velitjajem",
    "единую": "jedinoejoe",
    "небеси": "njebesi",
    "царствие": "tsarstvieje",
    "мое": "moje",
    "мене": "menje",
    "мне": "mnje",
}

# Nederlands → Cyrillisch: digraphen (langste match eerst).
_NL_TO_CYR_DIGRAPHS: tuple[tuple[str, str], ...] = (
    ("eeuwen", "эувен"),  # vaste uitzondering vóór ``ee``
    ("sch", "сх"),
    ("ch", "х"),
    ("ng", "нг"),
    ("nk", "нк"),
    ("aa", "а"),
    ("ee", "ей"),
    ("oo", "о"),
    ("uu", "ю"),
    ("oe", "у"),
    ("ie", "и"),
    ("ei", "ей"),
    ("ij", "ей"),
    ("ou", "ау"),
    ("au", "ау"),
    ("eu", "ёй"),
    ("th", "т"),
    ("qu", "кв"),
)

_NL_TO_CYR_SINGLE: dict[str, str] = {
    "a": "а",
    "b": "б",
    "c": "к",
    "d": "д",
    "e": "е",
    "f": "ф",
    "g": "х",
    "h": "х",
    "i": "и",
    "j": "й",
    "k": "к",
    "l": "л",
    "m": "м",
    "n": "н",
    "o": "о",
    "p": "п",
    "q": "к",
    "r": "р",
    "s": "с",
    "t": "т",
    "u": "у",
    "v": "в",
    "w": "в",
    "x": "кс",
    "y": "й",
    "z": "з",
}

# Hele-woord overrides (lowercase → Cyrillisch; case via ``_case_like``).
_NL_OVERRIDES: dict[str, str] = {
    "heer": "хиир",
    # Kyrie (eleison): in het Nederlands gezongen; ``y`` klinkt als ``ie``.
    # Per lettergreep (``ky``) en als heel woord.
    "ky": "ки",
    "kyrie": "кирие",
    "amen": "аминь",
    "amin": "аминь",
    "amin'": "аминь",
    "christus": "христус",
    "alleluia": "аллелуиа",
    "eeuwen": "эувен",
    "eer": "ир",
    "en": "эн",
    "den": "дэн",
    "god": "ход",
    "glorie": "хлори",
    "geest": "хейст",
    "vergeef": "верхейф",
}

# ``den`` geldt alleen als los woord: in ge-be-den, Hei-den, ... is het een
# lettergreep en volgt die de gewone regels (``ден``). De andere overrides
# gelden ook voor een stuk van een woord (``ky`` in ky-ri-e, ``heer`` in
# heer-lijk-heid, ``en`` in En-ge-len). Zie ``heel_woord``.
_NL_ALLEEN_HEEL_WOORD = frozenset({"den"})
_NL_OVERRIDES_IN_WOORD: dict[str, str] = {
    k: v for k, v in _NL_OVERRIDES.items() if k not in _NL_ALLEEN_HEEL_WOORD
}


def _is_cyrillic_char(ch: str) -> bool:
    o = ord(ch)
    return (
        0x0400 <= o <= 0x04FF
        or 0x0500 <= o <= 0x052F
        or 0x2DE0 <= o <= 0x2DFF
        or 0xA640 <= o <= 0xA69F
    )


def has_cyrillic(text: str) -> bool:
    return any(_is_cyrillic_char(c) for c in text)


def has_latin_letter(text: str) -> bool:
    return any("a" <= c.lower() <= "z" for c in text)


def detect_direction(text: str) -> Direction | None:
    """Richting uit schrift van de token; ``None`` als niet te bepalen."""
    cyr = has_cyrillic(text)
    lat = has_latin_letter(text)
    if cyr and not lat:
        return "ksl_to_latin"
    if lat and not cyr:
        return "nl_to_cyrillic"
    if cyr:
        return "ksl_to_latin"
    return None


# Talen waarvoor transliteratieregels bestaan. ``None``/``auto``: niet opgegeven,
# dus Nederlands of Kerkslavisch, af te lezen aan het schrift.
_TRANSLIT_TALEN = frozenset({"nl", "ksl", "auto"})


def taal_allows_translit(taal: str | None) -> bool:
    """False voor een andere taal (``@taal ro``, ``el``, …): niet translitereren."""
    return taal is None or taal.strip().lower() in _TRANSLIT_TALEN


def _without_other_taal_passages(source: str) -> str:
    """VSA-bron zonder de regels die onder een niet-translitereerbare ``@taal`` vallen."""
    from .vsa_comments import TAAL_DIRECTIVE_LINE_RE

    kept: list[str] = []
    allowed = True
    for line in source.splitlines(keepends=True):
        match = TAAL_DIRECTIVE_LINE_RE.match(line)
        if match is not None:
            allowed = taal_allows_translit(match.group(1))
        elif allowed:
            kept.append(line)
    return "".join(kept)


def _lyric_text_for_translit(path: Path) -> str:
    """Alleen de gezongen tekst die voor transliteratie in aanmerking komt.

    Geen stemregels, frontmatter of commentaar. Passages in een taal zonder
    transliteratieregels (``@taal ro`` e.d.) tellen niet mee.
    """
    source = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".vsa":
        from .text_export import plain_text_from_vsa

        return plain_text_from_vsa(_without_other_taal_passages(source))

    from .mvsa_parse import parse_mvsa
    from .mvsa_validate import is_lyrics_stem

    parts: list[str] = []
    for section in parse_mvsa(source).sections:
        for system in section.systems:
            primary = next((m for m in system.markers if is_lyrics_stem(m)), None)
            if primary is None:
                continue
            if not taal_allows_translit(system.context.taal_for("L")):
                continue
            for measure in system.measures:
                for position in measure.lyrics.get(primary) or []:
                    parts.extend(position.syllables)
    return " ".join(parts)


def transliterate_document(document, modus: str):
    """VSA-document met de transliteratie op de plaats van de brontekst.

    *modus* is ``latn`` of ``cyrl``. Tekst die al in dat schrift staat, of in een
    taal zonder transliteratie, blijft gelijk. Lettergreeptekens (``-`` en ``=``)
    blijven staan; de renderer verwerkt ze zoals in de brontekst.
    """
    from .ast import Document, ScopeNode, TextNode

    if normalize_translit_modus(modus) == "both":
        raise ValueError("alleen één schrift kan de brontekst vervangen (latn of cyrl)")

    def token(text: str, taal: str | None, *, heel: bool = True) -> str:
        direction = detect_direction(text)
        if not taal_allows_translit(taal) or not modus_allows_direction(modus, direction):
            return text
        return render_syllable(text, direction=direction, heel_woord=heel)

    def convert(node, vorige, volgende):
        if isinstance(node, ScopeNode):
            heel = heel_woord(vorige, node.text, volgende)
            return replace(node, text=token(node.text, node.taal, heel=heel))
        if isinstance(node, TextNode):
            # Per woord, want de richting kan binnen vrije tekst wisselen.
            # Alleen het eerste en laatste deel kunnen aan een buur vastzitten.
            parts = re.split(r"(\s+)", node.text)
            out = []
            for i, p in enumerate(parts):
                heel = heel_woord(
                    vorige if i == 0 else None,
                    p,
                    volgende if i == len(parts) - 1 else None,
                )
                out.append(token(p, node.taal, heel=heel))
            return replace(node, text="".join(out))
        return node

    nodes = document.nodes
    return Document(
        nodes=[
            convert(
                node,
                nodes[i - 1] if i > 0 else None,
                nodes[i + 1] if i + 1 < len(nodes) else None,
            )
            for i, node in enumerate(nodes)
        ]
    )


def translit_schriften_for_source(path: Path | str) -> tuple[str, ...]:
    """Welke transliteraties een ``.vsa``/``.mvsa`` nodig heeft: ``latn``, ``cyrl``.

    Gezongen tekst in Cyrillisch schrift → ``latn``; in Latijns schrift → ``cyrl``.
    """
    p = Path(path)
    if p.suffix.lower() not in {".vsa", ".mvsa"}:
        return ()
    text = _lyric_text_for_translit(p)
    modi: list[str] = []
    if has_cyrillic(text):
        modi.append("latn")
    if any(c.isalpha() and not _is_cyrillic_char(c) for c in text):
        modi.append("cyrl")
    return tuple(modi)


def _case_like(src: str, mapped: str) -> str:
    if not mapped:
        return mapped
    # Één hoofdletter (Cyrillisch of Latijn) mag digraphen niet volledig
    # uppercasen (Х→CH, Ц→TS); alleen bij hele woorden in HOOFDLETTERS.
    if len(src) > 1 and src.isupper():
        return mapped.upper()
    if src[:1].isupper():
        return mapped[:1].upper() + mapped[1:]
    return mapped


def _strip_stress(text: str) -> str:
    """Verwijder kombinerende accenten (kerkslavische klemtoontekens)."""
    return "".join(c for c in text if not (0x0300 <= ord(c) <= 0x036F))


def _lookup_override(text: str, table: dict[str, str]) -> str | None:
    key = _strip_stress(text).casefold()
    # Normaliseer typografische apostrof → toetsenbord-'.
    key = key.replace("\u2019", "'").replace("\u02bc", "'")
    mapped = table.get(key)
    if mapped is None:
        return None
    return _case_like(text, mapped)


def _plakt(ch: str) -> bool:
    """Hoort *ch* bij een woord dat doorloopt (letter of lettergreepteken)?"""
    return ch.isalpha() or ch in "-=\u00ad'\u2019\u02bc"


def _node_tekst(node) -> str | None:
    if type(node).__name__ in ("TextNode", "ScopeNode"):
        return node.text or None
    return None


def heel_woord(vorige, tekst: str, volgende) -> bool:
    """Staat *tekst* los, of plakt hij aan de tekst van een buurknoop vast?

    *vorige* en *volgende* zijn de buurknopen (``TextNode``/``ScopeNode``; andere
    soorten en ``None`` tellen als woordgrens). In ``{/ge}{/be_}den`` is ``den``
    geen heel woord; in ``de {/en} van`` is ``en`` dat wel.
    """
    if not tekst:
        return True
    links = _node_tekst(vorige)
    if links and _plakt(links[-1]) and _plakt(tekst[0]):
        return False
    rechts = _node_tekst(volgende)
    if rechts and _plakt(rechts[0]) and _plakt(tekst[-1]):
        return False
    return True


def _is_cyr_vowel(ch: str) -> bool:
    return ch.lower() in "аеёиоуыэюяѣіїѧѫѹѡѥ"


def _ksl_e_to_latin(prev: str | None, *, word_initial: bool, word_final: bool) -> str:
    """``е`` → ``je`` of ``e`` volgens bevroren expert-keuzes."""
    if word_initial:
        return "je"
    if prev is None:
        return "je"
    p = prev.lower()
    if p in _KSL_E_PLAIN_AFTER:
        return "e"
    if _is_cyr_vowel(p) or p in "'ьъ":
        return "je"
    if p in _KSL_E_JE_AFTER:
        return "je"
    # Woord-einde: ``je`` na klinker / н д л; anders ``e`` (Christe, niet Christje).
    # ``воскресе`` e.d. via override → …sje.
    if word_final and (_is_cyr_vowel(p) or p in _KSL_E_JE_AFTER or p in "'ьъ"):
        return "je"
    return "e"


def render_ksl_to_latin(text: str) -> str:
    hit = _lookup_override(text, _KSL_OVERRIDES)
    if hit is not None:
        return hit

    raw = _strip_stress(text)
    # Digraph ``пре`` aan woordbegin / na niet-letter → ``pre`` (geen prje).
    out: list[str] = []
    i = 0
    n = len(raw)
    prev_cyr: str | None = None
    while i < n:
        ch = raw[i]
        lower = ch.lower()

        # ``ий`` / ``ый`` → ``iej`` (Krepkiej, Bozjiej, …).
        if i + 1 < n and lower in "иы" and raw[i + 1].lower() == "й":
            chunk = raw[i : i + 2]
            out.append(_case_like(chunk, "iej"))
            prev_cyr = raw[i + 1]
            i += 2
            continue

        # ``пре`` zonder ``je`` (Пресвятая, …).
        if lower == "п" and raw[i : i + 3].casefold() == "пре":
            if prev_cyr is None or not _is_cyrillic_char(prev_cyr):
                chunk = raw[i : i + 3]
                out.append(_case_like(chunk, "pre"))
                prev_cyr = raw[i + 2]
                i += 3
                continue

        # ``ец`` → ``ets`` (е niet als je).
        if lower == "е" and i + 1 < n and raw[i + 1].lower() == "ц":
            out.append(_case_like(ch, "e"))
            prev_cyr = ch
            i += 1
            continue

        if lower == "е":
            word_initial = prev_cyr is None or not _is_cyrillic_char(prev_cyr)
            # word_final: rest is geen Cyrillische letter meer.
            rest = raw[i + 1 :]
            word_final = not any(_is_cyrillic_char(c) for c in rest)
            mapped = _ksl_e_to_latin(
                prev_cyr, word_initial=word_initial, word_final=word_final
            )
            out.append(_case_like(ch, mapped))
            prev_cyr = ch
            i += 1
            continue

        if lower == "ь":
            out.append("'")
            prev_cyr = ch
            i += 1
            continue

        if lower in _KSL_TO_LATIN:
            out.append(_case_like(ch, _KSL_TO_LATIN[lower]))
            prev_cyr = ch
            i += 1
            continue

        out.append(ch)
        if _is_cyrillic_char(ch):
            prev_cyr = ch
        elif ch.isalpha():
            prev_cyr = ch
        i += 1
    return "".join(out)


def render_nl_to_cyrillic(text: str, *, heel_woord: bool = True) -> str:
    hit = _lookup_override(
        text, _NL_OVERRIDES if heel_woord else _NL_OVERRIDES_IN_WOORD
    )
    if hit is not None:
        return hit

    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if not ch.isalpha() and ch not in "'\u2019":
            out.append(ch)
            i += 1
            continue
        lower = text[i:].casefold()

        # ``ui``: woordbegin → ``ау``, anders ``ёй``.
        if lower.startswith("ui"):
            at_start = i == 0 or not text[i - 1].isalpha()
            repl = "ау" if at_start else "ёй"
            chunk = text[i : i + 2]
            out.append(_case_like(chunk, repl))
            i += 2
            continue

        matched = False
        for digraph, repl in _NL_TO_CYR_DIGRAPHS:
            if lower.startswith(digraph):
                chunk = text[i : i + len(digraph)]
                out.append(_case_like(chunk, repl))
                i += len(digraph)
                matched = True
                break
        if matched:
            continue
        single = _NL_TO_CYR_SINGLE.get(ch.lower())
        if single is None:
            out.append(ch)
        else:
            out.append(_case_like(ch, single))
        i += 1
    return "".join(out)


def render_syllable(
    text: str,
    *,
    direction: Direction | None = None,
    scheme: Scheme = "parochie",
    heel_woord: bool = True,
) -> str:
    """Zet één lettergreep/token om; onbekende richting → ongewijzigd.

    *heel_woord*: ``False`` als de token een stuk van een woord is (lettergreep,
    of tekst die aan een accentbereik vastzit). Nederlandse overrides die alleen
    voor een los woord gelden (``den``) worden dan overgeslagen.
    """
    if scheme != "parochie":
        raise ValueError(f"onbekend schema {scheme!r}")
    if not text:
        return text
    dir_ = direction or detect_direction(text)
    if dir_ is None:
        return text
    if dir_ == "ksl_to_latin":
        return render_ksl_to_latin(text)
    return render_nl_to_cyrillic(text, heel_woord=heel_woord)


def render_syllables(
    syllables: list[str],
    *,
    direction: Direction | None = None,
    scheme: Scheme = "parochie",
) -> list[str]:
    """Zelfde lengte als *syllables*; 1:1 mapping per token."""
    return [
        render_syllable(s, direction=direction, scheme=scheme) for s in syllables
    ]


# Bogoroditse-frase (canonieke Latijnse hulptekst, regels).
BOGORODITSE_LATIN_LINES: tuple[str, ...] = (
    "Bogoroditse Djevo radoejsja",
    "Blagodatnaja Marieje Gospod' s Tobojoe",
    "Blagoslovenna Ty v zjenach",
    "I blagosloven Plod tjreva Tvojego",
    "Jako Spasa rodila jesi doesj nasjiech",
)


__all__ = [
    "BOGORODITSE_LATIN_LINES",
    "Direction",
    "Scheme",
    "TranslitModus",
    "detect_direction",
    "has_cyrillic",
    "has_latin_letter",
    "heel_woord",
    "modus_allows_direction",
    "normalize_translit_modus",
    "render_ksl_to_latin",
    "render_nl_to_cyrillic",
    "render_syllable",
    "render_syllables",
]
