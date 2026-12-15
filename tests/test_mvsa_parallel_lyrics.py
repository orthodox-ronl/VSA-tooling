"""Export van parallelle L / L1 naar MusicXML lyric numbers."""

from __future__ import annotations

from pathlib import Path

from vsa.mvsa_musicxml import export_mvsa_to_musicxml
from vsa.mvsa_musicxml import _lyric_number_for_marker

ROOT = Path(__file__).resolve().parents[1]
PARALLEL = (ROOT / "examples" / "mvsa" / "translit-parallel-l1-mini.mvsa").read_text(
    encoding="utf-8"
)
KSL_MINI = (ROOT / "examples" / "mvsa" / "translit-ksl-mini.mvsa").read_text(
    encoding="utf-8"
)


def test_lyric_number_for_marker() -> None:
    assert _lyric_number_for_marker("L") == 1
    assert _lyric_number_for_marker("lyrics") == 1
    assert _lyric_number_for_marker("L1") == 2
    assert _lyric_number_for_marker("L2") == 3






def test_hulptekst_still_works_without_l1() -> None:
    xml = export_mvsa_to_musicxml(KSL_MINI, layout="partituur", translit=True)
    assert 'lyric number="2"' in xml
    assert "<text>Svja</text>" in xml
