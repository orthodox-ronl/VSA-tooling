"""S8-uitzondering voor de oefenspeler: een noot per lettergreep."""

from __future__ import annotations

from pathlib import Path

from vsa.eigen_svg import export_mvsa_to_eigen_svg

CORPUS = Path(__file__).resolve().parents[1] / "examples" / "bug-cases" / "corib" / "alleluia-toon-2.mvsa"


def test_standaard_vouwt_recite_samen(tmp_path):
    svg = export_mvsa_to_eigen_svg(CORPUS, tmp_path / "a.svg").read_text(encoding="utf-8")
    assert 'data-kind="spacer"' in svg and 'data-kind="breve"' in svg


def test_oefenspeler_heeft_een_noot_per_lettergreep(tmp_path):
    svg = export_mvsa_to_eigen_svg(CORPUS, tmp_path / "b.svg", recite_per_lettergreep=True).read_text(encoding="utf-8")
    assert 'data-kind="spacer"' not in svg and 'data-kind="breve"' not in svg


def test_uitzondering_lekt_niet_naar_volgende_tekening(tmp_path):
    export_mvsa_to_eigen_svg(CORPUS, tmp_path / "c.svg", recite_per_lettergreep=True)
    svg = export_mvsa_to_eigen_svg(CORPUS, tmp_path / "d.svg").read_text(encoding="utf-8")
    assert 'data-kind="breve"' in svg


def test_noten_dragen_begin_en_duur_in_de_maat(tmp_path):
    """data-q / data-dq (kwarten binnen de maat): de oefenspeler legt zijn tijd hierop."""
    import re

    svg = export_mvsa_to_eigen_svg(CORPUS, tmp_path / "e.svg", recite_per_lettergreep=True).read_text(encoding="utf-8")
    noten = re.findall(r'<g class="note [^>]*>', svg)
    assert noten and all('data-q="' in n and 'data-dq="' in n for n in noten)
    eerste = next(n for n in noten if 'data-measure="1"' in n)
    assert 'data-q="0"' in eerste
