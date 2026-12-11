"""Unit-tests voor bidirectionele hulptekst (parochieschema, bevroren keuzes)."""

from __future__ import annotations

import pytest

from vsa.transliterate import (
    BOGORODITSE_LATIN_LINES,
    detect_direction,
    render_ksl_to_latin,
    render_nl_to_cyrillic,
    render_syllable,
    render_syllables,
)


@pytest.mark.parametrize(
    ("src", "expected"),
    [
        ("Свя", "Svja"),
        ("тый", "tiej"),
        ("Бо", "Bo"),
        ("же", "zje"),
        ("Креп", "Krep"),
        ("кый", "kiej"),
        ("Крепкий", "Krepkiej"),
        ("Божий", "Bozjiej"),
        ("Без", "Bez"),
        ("смертный", "smertniej"),
        ("ный", "niej"),
        ("По", "Po"),
        ("ми", "mi"),
        ("луй", "loej"),
        ("нас", "nas"),
        ("Господи", "Gospodi"),
        ("Господь", "Gospod'"),
        ("Аминь", "Amin'"),
        ("Иисусе", "Iesusje"),
        ("ныне", "nynje"),
        ("Дево", "Djevo"),
        ("Марие", "Marieje"),
        ("Трисвятое", "Trisvjatoje"),
        ("воскресе", "voskresje"),
        ("Богородице", "Bogoroditse"),
        ("Царице", "Tsaritse"),
        ("Пресвятая", "Presvjataja"),
        ("Небеси", "Njebesi"),
        ("Мое", "Moje"),
        ("Мене", "Menje"),
        ("Мне", "Mnje"),
        ("Христе", "Christe"),
        ("Величаем", "Velitjajem"),
        ("Единую", "Jedinoejoe"),
        ("Царствие", "Tsarstvieje"),
        ("Старец", "Starets"),
    ],
)
def test_ksl_to_latin_corpus(src: str, expected: str) -> None:
    assert render_ksl_to_latin(src) == expected


@pytest.mark.parametrize(
    ("src", "expected"),
    [
        ("Heer", "Хиир"),
        ("ont", "онт"),
        ("ferm", "ферм"),
        ("Amen", "Аминь"),
        ("Aan", "Ан"),
        ("U", "У"),
        ("schoen", "схун"),
        ("choral", "хорал"),
        ("en", "эн"),
        ("den", "дэн"),
        ("Eer", "Ир"),
        ("eeuwen", "эувен"),
        ("Eeuwen", "Эувен"),
        ("Geest", "Хейст"),
        ("vergeef", "верхейф"),
        ("Christus", "Христус"),
        ("Alleluia", "Аллелуиа"),
        ("God", "Ход"),
        ("Glorie", "Хлори"),
        ("huis", "хёйс"),  # ui middenin → ёй
        ("uit", "аут"),  # ui woordbegin → ау
        ("Heilige", "Хейлихе"),
    ],
)
def test_nl_to_cyrillic_corpus(src: str, expected: str) -> None:
    assert render_nl_to_cyrillic(src) == expected


def test_render_syllables_preserves_length() -> None:
    src = ["Свя", "тый", "Бо", "же"]
    out = render_syllables(src, direction="ksl_to_latin")
    assert len(out) == len(src)
    assert out == ["Svja", "tiej", "Bo", "zje"]


def test_auto_detect_direction() -> None:
    assert detect_direction("Свя") == "ksl_to_latin"
    assert detect_direction("Heer") == "nl_to_cyrillic"
    assert detect_direction("...") is None
    assert render_syllable("Свя") == "Svja"
    assert render_syllable("Heer") == "Хиир"
    assert render_syllable("...") == "..."


def test_uppercase_cyrillic_digraph_titlecase() -> None:
    """Één hoofdletter mag digraph niet volledig uppercasen (Х→Ch, niet CH)."""
    assert render_ksl_to_latin("Христе") == "Christe"
    assert render_ksl_to_latin("Царю") == "Tsarjoe"
    assert render_ksl_to_latin("Утешителю").startswith("Oe")


def test_source_case_followed_on_overrides() -> None:
    assert render_ksl_to_latin("ДЕВО") == "DJEVO"
    assert render_nl_to_cyrillic("HEER") == "ХИИР"


def test_bogoroditse_latin_lines() -> None:
    assert BOGORODITSE_LATIN_LINES[0] == "Bogoroditse Djevo radoejsja"
    assert "Gospod'" in BOGORODITSE_LATIN_LINES[1]
    assert BOGORODITSE_LATIN_LINES[1].startswith("Blagodatnaja Marieje")


def test_unknown_scheme_raises() -> None:
    with pytest.raises(ValueError, match="schema"):
        render_syllable("а", scheme="iso")  # type: ignore[arg-type]


def test_den_alleen_als_los_woord() -> None:
    assert render_syllable("den") == "дэн"
    assert render_syllable("den", heel_woord=False) == "ден"
    # Deze gelden ook binnen een woord.
    assert render_syllable("heer", heel_woord=False) == "хиир"
    assert render_syllable("ky", heel_woord=False) == "ки"
    assert render_syllable("En", heel_woord=False) == "Эн"


@pytest.mark.parametrize(
    ("vorige", "tekst", "volgende", "verwacht"),
    [
        ("be", "den", None, False),  # {/be_}den
        ("de ", "en", " van", True),  # de {/en} van
        (None, "den", ", ", True),  # {/den}, (leesteken is woordgrens)
        ("ver-", "eer", "d", False),
        (None, "", None, True),
    ],
)
def test_heel_woord(vorige, tekst, volgende, verwacht) -> None:
    from vsa.ast import ScopeNode, TextNode
    from vsa.transliterate import heel_woord

    def node(t):
        return None if t is None else TextNode(text=t)

    assert heel_woord(node(vorige), tekst, node(volgende)) is verwacht
    # Ook met een accentbereik als buur.
    if vorige is not None:
        buur = ScopeNode(height_modifier=[], text=vorige, length_modifier=[])
        assert heel_woord(buur, tekst, node(volgende)) is verwacht


def test_translit_document_gebeden() -> None:
    from vsa.parser import Parser
    from vsa.transliterate import transliterate_document

    doc = Parser("de {/ge}{/be_}den van den {/en} en").parse()
    out = "".join(n.text for n in transliterate_document(doc, "cyrl").nodes)
    assert out == "де хебеден ван дэн эн эн"
