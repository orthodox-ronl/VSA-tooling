"""Gesplitste stemmen (``B`` + ``B2``) als echte aparte stemmen.

Gebruikers krijgen nog ``MVSA-STEM-SPLIT``; deze tests zetten de ontwikkel-
schakelaar aan.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET

import pytest

from vsa.beginnoten import beginnoten_uit_musicxml
from vsa.mvsa_import import MvsaImportError, _reject_split_stems
from vsa.mvsa_musicxml import MvsaExportError, export_mvsa_to_musicxml
from vsa.mvsa_normalize import normalize_mvsa_text
from vsa.mvsa_parse import split_stems_allowed, stem_keys
from vsa.mvsa_transpose import transpose_mvsa_text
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
    with split_stems_allowed():
        xml = export(SOURCE)
    first, second = _lower_staff(xml)
    assert [v for v, _, _ in first] == ["1", "2", "3"]
    assert second == [("1", "C4", "up"), ("2", "F3", "down"), ("3", "F2", "down")]
    field = _root(xml).find(
        "identification/miscellaneous/miscellaneous-field[@name='vsa-stemmen']"
    )
    assert field is not None and field.text == "P1:1=S,2=A;P2:1=T,2=B,3=B2"


def test_split_stem_starting_notes(tmp_path):
    with split_stems_allowed():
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
    with split_stems_allowed():
        xml = _direct(rewrite(SOURCE))
    assert _lower_staff(xml)[1] == [
        ("1", "C4", "up"),
        ("2", "F3", "down"),
        ("3", "F2", "down"),
    ]


def test_more_than_four_voices_on_a_staff_is_error():
    lines = "".join(f"{n}: f ||\n" for n in ("T", "T2", "B", "B2", "B3"))
    with split_stems_allowed(), pytest.raises(MvsaExportError, match="vier stemmen"):
        _direct(f"{HEAD}L: Heer ||\nS: a ||\nA: f ||\n{lines}")


def test_import_rejects_split_stem_musicxml():
    with split_stems_allowed():
        xml = _direct(SOURCE)
    with pytest.raises(MvsaImportError, match="gesplitste stemmen"):
        _reject_split_stems(xml)


def test_long_stem_names_export_like_letters():
    short = f"{HEAD}{ONE}".replace("B2: f- |\n", "")
    long = short.replace("S: a", "Sop: a").replace("B: f", "Bas: f")
    assert _direct(long) == _direct(short)


@pytest.mark.parametrize("export", [_direct, _via_ir])
@pytest.mark.parametrize("split_first", [False, True])
def test_split_stem_in_one_section_only_stays_in_its_measure(export, split_first):
    plain = ONE.replace("B2: f- |\n", "")
    parts = [TWO, plain] if split_first else [plain, TWO]
    with split_stems_allowed():
        text = "".join(f"@sectie s{i}\n{p}\n" for i, p in enumerate(parts))
        xml = export(HEAD + text)
    voices = [[v for v, _, _ in measure] for measure in _lower_staff(xml)]
    both, three = ["1", "2"], ["1", "2", "3"]
    assert voices == ([three, both] if split_first else [both, three])
