"""Gesplitste stemmen (``B`` + ``B2``) als echte aparte stemmen.

"""

from __future__ import annotations

import xml.etree.ElementTree as ET

import pytest

from vsa.beginnoten import beginnoten_uit_musicxml
from vsa.mvsa_import import MvsaImportError, _reject_split_stems
from vsa.mvsa_musicxml import export_mvsa_to_musicxml
from vsa.mvsa_normalize import normalize_mvsa_text
from vsa.mvsa_parse import stem_keys
from vsa.mvsa_transpose import transpose_mvsa_text
from vsa.mvsa_mscz import hide_unisono_extra_voices
from vsa.mvsa_validate import validate_mvsa_text
from vsa.score_ir import export_mvsa_to_score_ir
from vsa.score_ir_musicxml import score_ir_to_musicxml

HEAD = "@do F4\n@mode major\n@oct S=0 A=0 T=-1 B=-1\n\n"
ONE = "L: Heer |\nS: a |\nA: f |\nT: c |\nB: f |\nB2: f- |\n"
TWO = "L: ont ||\nS: a ||\nA: f ||\nT: c ||\nB: f ||\nB2: f- ||\n"
SOURCE = f"{HEAD}{ONE}\n{TWO}"


def _direct(text: str) -> str:
    return export_mvsa_to_musicxml(text)


def _via_ir(text: str) -> str:
    return score_ir_to_musicxml(export_mvsa_to_score_ir(text))


def _root(xml: str) -> ET.Element:
    return ET.fromstring(xml[xml.index("<score-partwise") :])


def _lower_staff(xml: str) -> list[list[tuple[str, str, str]]]:
    """Per maat (voice, noot, stokrichting) van de onderste balk."""
    part = _root(xml).findall("part")[1]
    return [
        [
            (
                n.findtext("voice"),
                f"{n.findtext('pitch/step')}{n.findtext('pitch/octave')}",
                n.findtext("stem"),
            )
            for n in measure.findall("note")
            if n.find("pitch") is not None
        ]
        for measure in part.findall("measure")
    ]


def test_stem_keys_keeps_letter_for_first_line():
    assert stem_keys(["S", "A", "T", "B", "B2"]) == {
        "S": "S",
        "A": "A",
        "T": "T",
        "B": "B",
        "B2": "B2",
    }
    assert stem_keys(["Sop", "Bas"]) == {"Sop": "S", "Bas": "B"}


@pytest.mark.parametrize("export", [_direct, _via_ir])
def test_split_stem_is_own_voice_on_same_staff(export):
    xml = export(SOURCE)
    first, second = _lower_staff(xml)
    assert [v for v, _, _ in first] == ["1", "2", "3"]
    assert second == [("1", "C4", "up"), ("2", "F3", "down"), ("3", "F2", "down")]
    field = _root(xml).find(
        "identification/miscellaneous/miscellaneous-field[@name='vsa-stemmen']"
    )
    assert field is not None and field.text == "P1:1=S,2=A;P2:1=T,2=B,3=B2"


def test_split_stem_starting_notes(tmp_path):
    xml = _direct(SOURCE)
    path = tmp_path / "stuk.musicxml"
    path.write_text(xml, encoding="utf-8")
    noten = beginnoten_uit_musicxml(path)
    assert noten is not None
    assert [n.stem for n in noten] == ["S", "A", "T", "B", "B2"]


@pytest.mark.parametrize(
    "rewrite",
    [
        lambda t: normalize_mvsa_text(t, pitch="vsa"),
        lambda t: normalize_mvsa_text(t, pitch="ag-vsa"),
        lambda t: transpose_mvsa_text(t, to="F4"),
    ],
)
def test_split_stem_survives_rewrite(rewrite):
    xml = _direct(rewrite(SOURCE))
    assert _lower_staff(xml)[1] == [
        ("1", "C4", "up"),
        ("2", "F3", "down"),
        ("3", "F2", "down"),
    ]


def test_import_rejects_split_stem_musicxml():
    xml = _direct(SOURCE)
    with pytest.raises(MvsaImportError, match="gesplitste stemmen"):
        _reject_split_stems(xml)


def test_long_stem_names_export_like_letters():
    short = f"{HEAD}{ONE}".replace("B2: f- |\n", "")
    long = short.replace("S: a", "Sop: a").replace("B: f", "Bas: f")
    assert _direct(long) == _direct(short)


@pytest.mark.parametrize("export", [_direct, _via_ir])
@pytest.mark.parametrize("split_first", [False, True])
def test_split_stem_in_one_section_only_sings_the_whole_piece(export, split_first):
    plain = ONE.replace("B2: f- |\n", "")
    parts = [TWO, plain] if split_first else [plain, TWO]
    text = "".join(f"@sectie s{i}\n{p}\n" for i, p in enumerate(parts))
    xml = export(HEAD + text)
    voices = [[v for v, _, _ in measure] for measure in _lower_staff(xml)]
    assert voices == [["1", "2", "3"]] * 2


# Systeem 2 laat B2 weg; systeem 3 zet B2 weer apart, met een relatieve toon.
GAP = f"""{HEAD}L: a_ |
S: a |
A: f |
T: c |
B: f |
B2: f- |

L: a_ |
S: - |
A: - |
T: - |
B: \\ |

L: a_ |
S: - |
A: - |
T: - |
B: - |
B2: - |
"""


def _pitches(xml, part, voice):
    root = ET.fromstring(xml)
    return [
        note.findtext("pitch/step") + note.findtext("pitch/octave")
        for p in root.findall("part")
        if p.get("id") == part
        for note in p.iter("note")
        if note.findtext("voice") == voice
    ]


@pytest.mark.parametrize("export", [_direct, _via_ir])
def test_missing_extra_voice_sings_with_lead(export):
    xml = export(GAP)
    lead, extra = _pitches(xml, "P2", "2"), _pitches(xml, "P2", "3")
    assert extra[0] != lead[0]  # eigen regel: octaaf lager
    assert extra[1:] == lead[1:]  # weggelaten, daarna `-` vanaf de lead
    assert validate_mvsa_text(GAP) == []


@pytest.mark.parametrize(
    "rewrite",
    [
        lambda t: normalize_mvsa_text(t, pitch="ag-vsa"),
        lambda t: transpose_mvsa_text(t, to="F4"),
    ],
)
def test_missing_extra_voice_survives_rewrite(rewrite):
    assert _pitches(_direct(rewrite(GAP)), "P2", "3") == _pitches(
        _direct(GAP), "P2", "3"
    )


def test_missing_lead_voice_is_error():
    text = GAP.replace("A: - |\n", "", 1)
    assert [d.code for d in validate_mvsa_text(text)] == ["MVSA-STEM-LEAD"]


def test_line_order_is_free():
    shuffled = "\n\n".join(
        "\n".join(reversed(block.splitlines())) if block.startswith("L:") else block
        for block in GAP.strip().split("\n\n")
    )
    mixed = shuffled.replace("B: f |\nA: f |", "A: f |\nB: f |")
    for text in (shuffled, mixed):
        assert validate_mvsa_text(text) == []
        assert _direct(text) == _direct(GAP)


def test_mscz_hides_only_unisono_notes_of_extra_voice():
    hidden = hide_unisono_extra_voices(_direct(GAP))
    notes = [
        (n.findtext("voice"), n.get("print-object"))
        for p in ET.fromstring(hidden[hidden.index("<score-partwise") :]).findall("part")
        if p.get("id") == "P2"
        for n in p.iter("note")
    ]
    assert [hide for voice, hide in notes if voice == "3"] == [None, "no", "no"]
    assert all(hide is None for voice, hide in notes if voice != "3")
    plain = _direct(f"{HEAD}L: a_ |\nS: a |\nA: f |\nT: c |\nB: f |\n")
    assert hide_unisono_extra_voices(plain) == plain


def test_mscz_drops_slur_between_hidden_notes():
    text = f"{HEAD}L: a_&_ |\nS: a&/ |\nA: f&- |\nT: c&- |\nB: f&/ |\nB2: f&/ |\n"
    hidden = hide_unisono_extra_voices(_direct(text))
    lower = ET.fromstring(hidden[hidden.index("<score-partwise") :]).findall("part")[1]
    slurs = {
        voice: sum(
            len(n.findall("notations/slur"))
            for n in lower.iter("note")
            if n.findtext("voice") == voice
        )
        for voice in ("2", "3")
    }
    assert slurs == {"2": 2, "3": 0}
