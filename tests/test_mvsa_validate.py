"""Tests for mvsa draft validate (structuur + sync)."""

from __future__ import annotations

from pathlib import Path

import pytest

from vsa.mvsa_validate import (
    _l_position_slots,
    _voice_position_slots,
    parse_regelidentifier,
    validate_mvsa_text,
)

EXAMPLES = Path(__file__).resolve().parents[1] / "examples" / "mvsa"


def test_l_recite_and_melisma_slots():
    # Recite = ``( … )`` (niet meer leidende ``~``); melisma-slots via ``&``.
    assert _l_position_slots(
        "(Al-le-lu-ia,) (Al-le-lu-ia,) al-le lu_&-&-&_ i_ a__"
    ) == [1, 1, 1, 1, 4, 1, 1]
    assert _l_position_slots("O Hei_.-li~&~-ge God_.&_.") == [1, 1, 2, 1, 2]
    assert _voice_position_slots("f#4 g4 f#4&g4 a4 g4&a4") == [1, 1, 2, 1, 2]


def test_validate_minimal_ok():
    text = """\
@do F4
@mode major

@sectie demo
L: a_ b_ ||
S: do re ||
A: do re ||
T: do re ||
B: do re ||
"""
    assert validate_mvsa_text(text) == []


def test_validate_hash_comment_between_lsatb_ok():
    """``#``-commentaar tussen LSATB-markers van hetzelfde systeem: toegestaan."""
    text = """\
@do F4
@mode major

@sectie demo
L: a_ b_ ||
# stemmen
S: do re ||
A: do re ||
T: do re ||
B: do re ||
"""
    assert validate_mvsa_text(text) == []


def test_validate_blank_line_separates_systems():
    """Lege regel eindigt een LSATB-systeem; daarna mag een nieuw systeem."""
    text = """\
@do F4
@mode major
@sectie demo
L: a_ |
S: do |
A: do |
T: do |
B: do |

L: b_ ||
S: re ||
A: re ||
T: re ||
B: re ||
"""
    diags = validate_mvsa_text(text)
    errors = [d for d in diags if d.severity == "error"]
    assert errors == [], errors
    assert not any(d.code == "MVSA-MARKER-DUP" for d in diags)


def test_validate_blank_line_inside_system_splits():
    """Lege regel midden in L/S/A/T/B breekt het systeem (marker-volgorde)."""
    text = """\
@do F4
@mode major
@sectie demo
L: a_ b_ |

S: do re |
A: do re |
T: do re |
B: do re |

L: c_ ||
S: mi ||
A: mi ||
T: mi ||
B: mi ||
"""
    diags = validate_mvsa_text(text)
    assert any(d.code == "MVSA-MARKERS" for d in diags), diags


def test_validate_sync_mismatch():
    text = """\
@sectie demo
L: a_ b_ c_ ||
S: do re ||
"""
    diags = validate_mvsa_text(text)
    assert any(d.code == "MVSA-SYNC" for d in diags)


def test_validate_unknown_directive():
    text = """\
@voices =:x
@sectie demo
L: a_ ||
S: do ||
"""
    diags = validate_mvsa_text(text)
    unknown = [d for d in diags if d.code == "MVSA-DIRECTIVE"]
    assert unknown, diags
    assert unknown[0].severity == "warning"
    assert "onbekende" in unknown[0].message


def test_validate_invalid_keyword_form_is_warning():
    text = """\
@1foo
@sectie demo
L: a_ ||
S: do ||
"""
    diags = validate_mvsa_text(text)
    errors = [d for d in diags if d.severity == "error"]
    assert errors == [], errors
    assert any(
        d.code == "MVSA-DIRECTIVE"
        and d.severity == "warning"
        and "ongeldige" in d.message
        for d in diags
    )


def test_validate_noop_separator_splits_systems():
    """``@---`` blijft een geldige (optionele) systemscheider naast lege regels."""
    text = """\
@do F4
@mode major
@sectie demo
L: a_ |
S: do |
A: do |
T: do |
B: do |
@---
L: b_ ||
S: re ||
A: re ||
T: re ||
B: re ||
"""
    diags = validate_mvsa_text(text)
    errors = [d for d in diags if d.severity == "error"]
    assert errors == [], errors
    assert not any(d.code == "MVSA-MARKER-DUP" for d in diags)


def test_validate_noop_separator_spaced_form():
    text = """\
@sectie demo
L: a_ |
S: do |
@ ---
L: b_ ||
S: re ||
"""
    diags = validate_mvsa_text(text)
    assert not any(d.code == "MVSA-MARKER-DUP" for d in diags)
    assert not any(d.code == "MVSA-DIRECTIVE" for d in diags)


def test_validate_noop_separator_allows_trailing_comment():
    """``@--- …`` / ``@ --- …``: tekst na de streepjes is commentaar."""
    from vsa.mvsa_validate import is_noop_separator_directive

    assert is_noop_separator_directive("---", "")
    assert is_noop_separator_directive("---", "volgende frase")
    assert is_noop_separator_directive("", "---")
    assert is_noop_separator_directive("", "--- zie blad 2")
    assert not is_noop_separator_directive("", "-- niet drie")
    assert not is_noop_separator_directive("tekst", "---")

    text = """\
@do F4
@mode major
@sectie demo
L: a_ |
S: do |
A: do |
T: do |
B: do |
@--- tweede systeem (commentaar)
L: b_ ||
S: re ||
A: re ||
T: re ||
B: re ||
@ --- ook met spatie vóór ---
L: c_ ||
S: mi ||
A: mi ||
T: mi ||
B: mi ||
"""
    diags = validate_mvsa_text(text)
    errors = [d for d in diags if d.severity == "error"]
    assert errors == [], errors
    assert not any(d.code == "MVSA-MARKER-DUP" for d in diags)
    assert not any(d.code == "MVSA-DIRECTIVE" for d in diags)


def test_validate_tekst_ok_and_bad():
    ok = """\
@do F4
@mode major
@title "(1a) Demo"
@tekst "P: Gezegend … der eeuwen"
@sectie demo
L: a_ ||
S: do ||
A: do ||
T: do ||
B: do ||
"""
    assert validate_mvsa_text(ok) == []

    bad = """\
@tekst zonder-quotes
@sectie demo
L: a_ ||
S: do ||
"""
    diags = validate_mvsa_text(bad)
    assert any(d.code == "MVSA-TEKST" and d.severity == "error" for d in diags)


def test_validate_title_bad():
    text = """\
@title zonder-quotes
@sectie demo
L: a_ ||
S: do ||
"""
    diags = validate_mvsa_text(text)
    assert any(d.code == "MVSA-META" and d.severity == "error" for d in diags)


def test_validate_tempo_ok_and_bad():
    ok = """\
@tempo 72
@sectie demo
L: a_ ||
S: do ||
A: do ||
T: do ||
B: do ||
"""
    assert validate_mvsa_text(ok) == []

    ok_label = """\
@tempo 72 "Andante"
@sectie demo
L: a_ ||
S: do ||
A: do ||
T: do ||
B: do ||
"""
    assert validate_mvsa_text(ok_label) == []

    bad = """\
@tempo langzaam
@sectie demo
L: a_ ||
S: do ||
"""
    diags = validate_mvsa_text(bad)
    assert any(d.code == "MVSA-TEMPO" and d.severity == "error" for d in diags)

    zero = """\
@tempo 0
@sectie demo
L: a_ ||
S: do ||
"""
    diags_zero = validate_mvsa_text(zero)
    assert any(d.code == "MVSA-TEMPO" for d in diags_zero)


def test_validate_tekst_orphan_warning():
    text = """\
@sectie demo
L: a_ ||
S: do ||
@tekst "zwevend"
"""
    diags = validate_mvsa_text(text)
    orphans = [d for d in diags if d.code == "MVSA-TEKST" and d.severity == "warning"]
    assert orphans, diags
    assert "zonder volgend" in orphans[0].message


def test_validate_nieuw_systeem_ok_and_bad():
    ok = """\
@do F4
@mode major
@sectie demo
L: a_ |
S: do |
A: do |
T: do |
B: do |
@nieuw-systeem
L: b_ ||
S: re ||
A: re ||
T: re ||
B: re ||
"""
    assert validate_mvsa_text(ok) == []

    for synonym in ("nieuw-systeem", "systeembreuk", "mscz-newline"):
        ok_syn = ok.replace("@nieuw-systeem", f"@{synonym}", 1)
        assert validate_mvsa_text(ok_syn) == [], synonym

    bad = """\
@nieuw-systeem extra
@sectie demo
L: a_ ||
S: do ||
"""
    diags = validate_mvsa_text(bad)
    assert any(d.code == "MVSA-MSCZ-NEWLINE" and d.severity == "error" for d in diags)
    assert any("@nieuw-systeem" in d.message for d in diags)


def test_validate_nieuw_systeem_orphan_warning():
    text = """\
@sectie demo
L: a_ ||
S: do ||
@systeembreuk
"""
    diags = validate_mvsa_text(text)
    orphans = [
        d for d in diags if d.code == "MVSA-MSCZ-NEWLINE" and d.severity == "warning"
    ]
    assert orphans, diags
    assert "zonder volgend" in orphans[0].message
    assert "@systeembreuk" in orphans[0].message


def test_validate_height_token_elm_on_stem():
    """L-duur '_' hoort niet op de stem; validate moet MVSA-HOOGTE melden met regel."""
    text = """\
@do F4
@mode major

@sectie demo
L: le.&. ||
S: _&/ ||
A: -&- ||
T: -&/ ||
B: -&- ||
"""
    diags = validate_mvsa_text(text)
    hoogte = [d for d in diags if d.code == "MVSA-HOOGTE"]
    assert hoogte, diags
    assert hoogte[0].line == 6
    assert "_'" in hoogte[0].message or "'_'" in hoogte[0].message
    assert "positie" in hoogte[0].message


def test_validate_accepts_restrike_slot_equals_on_stem():
    """``=`` is een stemslot: zelfde toon opnieuw aanslaan (geen hold)."""
    text = """\
@do F4
@sectie demo
L: a.&. b ||
S: c5&= - ||
A: a4&= - ||
T: c4&- - ||
B: f3&= - ||
"""
    assert validate_mvsa_text(text) == []


def test_validate_rejects_mixed_slash_ehm():
    """``\\/`` en ``/\\`` zijn geen EHM (alleen unidirectioneel /… of \\…)."""
    from vsa.mvsa_parse import is_valid_height_slot

    assert is_valid_height_slot("/")
    assert is_valid_height_slot("\\")
    assert is_valid_height_slot("/3")
    assert is_valid_height_slot("\\4")
    assert is_valid_height_slot("#\\")
    assert not is_valid_height_slot("\\/")
    assert not is_valid_height_slot("/\\")
    assert not is_valid_height_slot("/\\/")

    text = """\
@do F4
@mode major

@sectie demo
L: Al-&-&-&.&.&- ||
S: -&/&\\&\\&/&/ ||
A: -&/&\\&\\&/&/ ||
T: -&-&-&\\2&/2&- ||
B: \\3&-&-&/&\\/&/3 ||
"""
    diags = validate_mvsa_text(text)
    hoogte = [d for d in diags if d.code == "MVSA-HOOGTE"]
    assert hoogte, diags
    assert any("\\\\/" in d.message or "/\\\\" in repr(d.message) or "\\/" in d.message for d in hoogte)
    assert any("positie" in d.message and "slot" in d.message for d in hoogte)
    # Regel van de B-stem
    assert hoogte[0].line >= 5


def test_chromatic_stay_ehm_not_stripped_as_elm():
    """``+-`` / ``#-`` in melisma: stay-EHM, niet trailing ELM-``-`` strippen."""
    from vsa.mvsa_parse import parse_voice_positions, _strip_trailing_elms

    assert _strip_trailing_elms("+-") == "+-"
    assert _strip_trailing_elms("#-") == "#-"
    assert _strip_trailing_elms("b-") == "b-"
    assert _strip_trailing_elms("-&-&+-") == "-&-&+-"
    assert parse_voice_positions("-&-&+-")[0].slots == ["-", "-", "+-"]
    # Duur-ELM ná EHM mag wél weg: ``+-_`` → ``+-``
    assert _strip_trailing_elms("+-_") == "+-"
    # Absolute toon + duur blijft werken
    assert _strip_trailing_elms("a4_") == "a4"
    assert _strip_trailing_elms("si-__") == "si-"

    text = """\
@do F4
@mode major
@sectie x
L: a_&_&_ ||
S: g&-&+- ||
A: d&-&#- ||
T: bb&-&- ||
B: g&-&- ||
"""
    diags = validate_mvsa_text(text)
    errors = [d for d in diags if d.severity == "error"]
    assert not errors, errors


def test_validate_eof_closes_section_on_final_bar():
    """EOF sluit de open sectie; ``|`` volstaat (geen IMPLICIT-warning)."""
    text = """\
@sectie demo
L: a_ |
S: do |
"""
    diags = validate_mvsa_text(text)
    assert not any(d.severity == "error" for d in diags), diags
    assert not any(d.code == "MVSA-SECTIE-IMPLICIT" for d in diags)


def test_validate_new_sectie_closes_previous_on_final_bar():
    """Nieuwe ``@sectie`` opent een nieuwe adresseerbare sectie."""
    text = """\
@sectie a
L: a_ |
S: do |

@sectie b
L: b_ ||
S: re ||
"""
    diags = validate_mvsa_text(text)
    assert not any(d.severity == "error" for d in diags), diags
    assert not any(d.code == "MVSA-SECTIE-IMPLICIT" for d in diags)


def test_named_sectie_keeps_systems_after_double_bar():
    """``||`` midden in een ``@sectie`` sluit die sectie niet (litanie-antwoord)."""
    from vsa.mvsa_parse import parse_mvsa

    text = """\
@do F4
@mode major
@sectie eerste
L: a_ ||
S: do ||
A: do ||
T: do ||
B: do ||

L: b_ ||
S: re ||
A: re ||
T: re ||
B: re ||

@sectie tweede
L: c_ ||
S: mi ||
A: mi ||
T: mi ||
B: mi ||
"""
    doc = parse_mvsa(text)
    by_id = {s.id: s for s in doc.sections if s.id}
    assert set(by_id) == {"eerste", "tweede"}
    assert len(by_id["eerste"].systems) == 2
    assert len(by_id["tweede"].systems) == 1
    assert by_id["eerste"].systems[0].ends_with_double_bar is True
    assert by_id["eerste"].systems[1].ends_with_double_bar is True
    diags = validate_mvsa_text(text)
    assert not any(d.code == "MVSA-SECTIE-EARLY" for d in diags)


def test_validate_blok_no_implicit_sectie_warning():
    """Tussen @blok's is geen || vereist; geen SECTIE-IMPLICIT."""
    text = """\
@do F4
@mode major
@speelplan 1, 2

@blok 1
L: a_ |
S: do |
A: do |
T: do |
B: do |

@blok 2
L: b_ |
S: re |
A: re |
T: re |
B: re |
"""
    diags = validate_mvsa_text(text)
    assert not any(d.code == "MVSA-SECTIE-IMPLICIT" for d in diags)
    assert not any(d.severity == "error" for d in diags)


@pytest.mark.parametrize(
    "name",
    [
        "1a-vredeslitanie.mvsa",
        "alleluia-toon-1.mvsa",
        "alleluia-toon-8.mvsa",
        "kleine-intocht-zondag-hemelum.mvsa",
        "trisagion-8a-slav-hemelum.mvsa",
    ],
)
def test_examples_mvsa_ok(name: str):
    path = EXAMPLES / name
    diags = validate_mvsa_text(path.read_text(encoding="utf-8"), source=str(path))
    errors = [d for d in diags if d.severity == "error"]
    assert errors == [], errors


def test_leading_utf8_bom_is_ignored():
    """Windows-editors zetten soms UTF-8 BOM; dat mag geen MVSA-LINE geven."""
    text = "\ufeff# comment\n@do F4\n@mode major\n@sectie x\nL: a_ ||\nS: do ||\nA: do ||\nT: do ||\nB: do ||\n"
    diags = validate_mvsa_text(text)
    errors = [d for d in diags if d.severity == "error"]
    assert errors == [], errors
    assert not any(d.code == "MVSA-LINE" for d in diags)


@pytest.mark.parametrize(
    ("line", "stem", "ehm", "lyrics"),
    [
        ("S: do ||", "S", None, False),
        ("S-: / ||", "S", "-", False),
        ("S/3: / ||", "S", "/3", False),
        ("T\\6: \\ ||", "T", "\\6", False),
        ("L1: a_ ||", "L1", None, True),
        ("lyrics: a_ ||", "lyrics", None, True),
        ("cantus: do ||", "cantus", None, False),
        ("S1/: / ||", "S1", "/", False),
    ],
)
def test_parse_regelidentifier_ok(line: str, stem: str, ehm: str | None, lyrics: bool):
    rid = parse_regelidentifier(line)
    assert rid is not None
    assert rid.stem_id == stem
    assert rid.ehm == ehm
    assert rid.is_lyrics is lyrics


@pytest.mark.parametrize(
    "line",
    [
        "S_: do ||",
        "S--: / ||",
        "no-colon",
        ": empty stem",
    ],
)
def test_parse_regelidentifier_rejects(line: str):
    assert parse_regelidentifier(line) is None


def test_validate_ehm_on_lyrics_error():
    text = """\
@sectie demo
L/: a_ ||
S: do ||
"""
    diags = validate_mvsa_text(text)
    assert any(d.code == "MVSA-EHM-L" for d in diags)


def test_validate_relative_identifier_ok():
    text = """\
@do F4
@mode major

@sectie demo
L: a_ b_ ||
S-: - / ||
A-: - / ||
T-: - / ||
B-: - / ||
"""
    assert validate_mvsa_text(text) == []


def _stem_codes(stems: str) -> list[str]:
    text = f"@do F4\n@mode major\n\nL: a_ ||\n{stems}"
    return [d.code for d in validate_mvsa_text(text) if d.code.startswith("MVSA-STEM")]


@pytest.mark.parametrize("name", ["cantus", "s", "X1"])
def test_validate_stem_with_other_first_letter_is_error(name):
    assert _stem_codes(f"{name}: c ||\n") == ["MVSA-STEM-LETTER"]


@pytest.mark.parametrize(
    "pair", [("B", "B2"), ("S1", "S2"), ("A", "A2"), ("T", "T2"), ("S", "Sop")]
)
def test_validate_split_stem_ok(pair):
    first, second = pair
    assert _stem_codes(f"{first}: c ||\n{second}: c ||\n") == []


@pytest.mark.parametrize("letters", [("T", "B"), ("S", "A")])
def test_validate_more_than_four_voices_on_a_staff_is_error(letters):
    a, b = letters
    stems = "".join(f"{n}: c ||\n" for n in (a, b, f"{a}2", f"{b}2", f"{b}3"))
    assert _stem_codes(stems) == ["MVSA-STEM-SPLIT"]


@pytest.mark.parametrize("stems", ["S: c ||\nB: c ||\n", "Sop: c ||\nB2: c ||\n"])
def test_validate_one_stem_per_letter_ok(stems):
    assert _stem_codes(stems) == []


def test_split_bars_reads_eindanker():
    from vsa.mvsa_validate import _split_bars

    sp = _split_bars("do / |mi re ||fa")
    assert sp.bar_tokens == ["|", "||"]
    assert sp.bar_anchors == ["mi", "fa"]
    assert sp.segments[0].strip() == "do /"
    assert sp.segments[1].strip() == "re"

    bare = _split_bars("do | re ||")
    assert bare.bar_anchors == [None, None]

    spaced = _split_bars("do | mi ||")
    assert spaced.bar_anchors == [None, None]
    assert spaced.segments[1].strip() == "mi"


def test_validate_bar_anchor_ok():
    text = """\
@do F4
@mode major

@sectie demo
L: a_ b_ ||
S: do / ||/
A: do - ||-
T: do / ||/
B: do - ||-
"""
    assert validate_mvsa_text(text) == []


def test_validate_bar_anchor_mismatch():
    text = """\
@do F4
@mode major

@sectie demo
L: a_ b_ ||
S: do / ||mi
A: do - ||-
T: do / ||/
B: do - ||-
"""
    diags = validate_mvsa_text(text)
    assert any(d.code == "MVSA-BAR-ANKER" and "S:" in d.message for d in diags)


def test_validate_bar_anchor_on_lyrics_error():
    text = """\
@sectie demo
L: a_||mi
S: do ||-
"""
    diags = validate_mvsa_text(text)
    assert any(d.code == "MVSA-BAR-ANKER" and "lyrics" in d.message for d in diags)


def test_validate_absolute_bar_anchor_ok():
    text = """\
@do F4
@mode major

@sectie demo
L: a_ ||
S: mi ||mi
A: do ||-
T: do ||-
B: do ||-
"""
    assert validate_mvsa_text(text) == []


def test_speelplan_ok():
    text = """\
@do F4
@mode major
@speelplan 1, 2, 1, 2

@blok 1
L: a_ |
S: do |
A: do |
T: do |
B: do |

@blok 2
L: b_ ||
S: re ||
A: re ||
T: re ||
B: re ||
"""
    diags = validate_mvsa_text(text)
    assert not any(d.severity == "error" for d in diags)


def test_speelplan_forbids_repeat_bar():
    text = """\
@do F4
@mode major
@speelplan 1, 2

@blok 1
L: a_ :|
S: do :|
A: do :|
T: do :|
B: do :|

@blok 2
L: b_ ||
S: re ||
A: re ||
T: re ||
B: re ||
"""
    diags = validate_mvsa_text(text)
    assert any(d.code == "MVSA-SPEELPLAN-REPEAT-BAR" for d in diags)


def test_speelplan_unknown_id():
    text = """\
@do F4
@mode major
@speelplan 1, 9

@blok 1
L: a_ ||
S: do ||
A: do ||
T: do ||
B: do ||
"""
    diags = validate_mvsa_text(text)
    assert any(d.code == "MVSA-SPEELPLAN-UNKNOWN-ID" for d in diags)


def test_speelplan_anon_section_error():
    text = """\
@do F4
@mode major
@speelplan 1

@blok 1
L: a_ ||
S: do ||
A: do ||
T: do ||
B: do ||

@sectie extra
L: b_ ||
S: re ||
A: re ||
T: re ||
B: re ||
"""
    diags = validate_mvsa_text(text)
    assert any(d.code == "MVSA-SPEELPLAN-ANON" for d in diags)


def test_validate_stem_rest_r_ok():
    """Stemrust ``r``/``R`` is een geldig hoogte-slot (niet hold ``-``)."""
    text = """\
@do G4
@mode major

@sectie demo
L: U,~&~&~&~ ||
S: f#4&r&r&r ||
A: d#4&R&r&r ||
T: b3&c4&b3&a3 ||
B: b2&c3&b2&a2 ||
"""
    assert validate_mvsa_text(text) == []


def test_validate_recite_interior_elm_errors():
    """``MVSA-RECITE-INTERIOR-ELM``: geen ``aan_`` ín de haakjes; kolom op ``_``."""
    from vsa.mvsa_validate import format_diagnostic

    bad = """\
@do F4
@mode major

@sectie demo
L: (op-stij-gen voor Uw aan_)-ge_-zicht,_ ||
S: a4                         /   \\2      ||
A: f4                         /   \\2      ||
T: c4                         -   -       ||
B: f3                         \\3  -       ||
"""
    diags = validate_mvsa_text(bad)
    hits = [d for d in diags if d.code == "MVSA-RECITE-INTERIOR-ELM"]
    assert hits
    d = hits[0]
    assert d.column is not None
    assert d.source_line is not None
    assert d.source_line[d.column - 1] == "_"
    rendered = format_diagnostic(d)
    assert "^" in rendered
    assert f"{d.line}:{d.column}:" in rendered


def test_validate_recite_elm_after_paren_ok():
    """ELM ná ``)`` of buiten de recite blijft geldig."""
    ok = """\
@do F4
@mode major

@sectie demo
L: (op-stij-gen voor) Uw aan_-ge_-zicht,_ ||
S: a4                 \\  /    /   \\2      ||
A: f4                 \\  /    /   \\2      ||
T: c4                 -  -    -   -       ||
B: f3                 \\3 /3   \\3  -       ||
"""
    assert validate_mvsa_text(ok) == []
    ok2 = """\
@do F4
@mode major

@sectie demo
L: (Zoon van God)_ a_ ||
S: Bb4             -  ||
A: g4              -  ||
T: c4              -  ||
B: c3              -  ||
"""
    assert validate_mvsa_text(ok2) == []


def test_validate_text_without_path_does_not_tty_prompt(monkeypatch):
    """Interne validate (o.a. na syllabify) mag geen TTY zonder pad starten."""
    import vsa.syllable_dict_check as check

    calls: list[int] = []

    def boom(*_a, **_k):
        calls.append(1)
        raise AssertionError("prompt_dictionary_fixes zonder pad")

    monkeypatch.setattr(check, "is_interactive_stdin", lambda stdin=None: True)
    monkeypatch.setattr(check, "prompt_dictionary_fixes", boom)

    text = """\
@do F4
@mode major
@oct S=0

L: (ge-nee-st) heer_ |
S: a4          -    |
"""
    validate_mvsa_text(text)
    assert calls == []


def test_format_diagnostic_nieuw_formaat():
    """F1-F4: code op de eerste regel, uitleg ingesprongen, geen ``error:``-woord."""
    from vsa.mvsa_validate import MvsaDiagnostic, format_diagnostic

    d = MvsaDiagnostic("MVSA-X", "Iets klopt niet.", 3, column=5, source_line="abcdefg")
    lines = format_diagnostic(d).splitlines()
    assert lines[0] == "3:5: MVSA-X"
    assert lines[1] == "  Iets klopt niet."
    assert lines[2] == "abcdefg"
    assert lines[3] == "    ^"
    w = MvsaDiagnostic("MVSA-W", "Let op.", 2, severity="warning")
    assert format_diagnostic(w).splitlines()[0] == "2: MVSA-W (waarschuwing)"
