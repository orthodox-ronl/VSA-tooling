"""O5: voortekening volgt @do/@mode; Cyrillisch krijgt een eigen lettertype."""

from __future__ import annotations

import pytest

from vsa.eigen_svg import export_mvsa_to_eigen_svg

BRON = """# proef

@do {do}
@mode {mode}

L: {tekst} ||
S: {noot}  ||
A: {noot}  ||
T: {noot}  ||
B: {noot}  ||
"""


def _svg(tmp_path, *, do="G4", mode="major", tekst="la__", noot="g4"):
    bron = tmp_path / "proef.mvsa"
    bron.write_text(BRON.format(do=do, mode=mode, tekst=tekst, noot=noot), encoding="utf-8")
    out = export_mvsa_to_eigen_svg(bron, tmp_path / "proef.svg")
    return out.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "do, mode, aantal",
    [("C4", "major", 0), ("G4", "major", 1), ("F4", "major", 1),
     ("Eb4", "major", 3), ("D4", "major", 2), ("A4", "minor", 0)],
)
def test_voortekening_op_beide_balken(tmp_path, do, mode, aantal):
    svg = _svg(tmp_path, do=do, mode=mode)
    assert svg.count('class="key-signature" data-staff="treble"') == aantal
    assert svg.count('class="key-signature" data-staff="bass"') == aantal


def test_toon_uit_voortekening_krijgt_geen_los_kruis(tmp_path):
    met = _svg(tmp_path, noot="f#4")
    assert 'class="accidental' not in met


def test_cyrillisch_lettertype_alleen_waar_nodig(tmp_path):
    assert "unicode-range:U+0400-052F" not in _svg(tmp_path)
    assert "unicode-range:U+0400-052F" in _svg(tmp_path, tekst="Бо__")


def test_systeem_meldt_zijn_inktgrenzen(tmp_path):
    svg = _svg(tmp_path)
    assert 'data-top="' in svg and 'data-bottom="' in svg
