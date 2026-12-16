"""Integratietests: hulptekst lyric number 2 en Coria-dubbelparts."""

from __future__ import annotations

from pathlib import Path

import pytest

from vsa.mvsa_musicxml import export_mvsa_to_musicxml
from vsa.mvsa_validate import validate_mvsa_text

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples" / "mvsa"

KSL_MINI = (EXAMPLES / "translit-ksl-mini.mvsa").read_text(encoding="utf-8")
NL_MINI = (EXAMPLES / "translit-nl-mini.mvsa").read_text(encoding="utf-8")
PARALLEL = (EXAMPLES / "translit-parallel-l1-mini.mvsa").read_text(
    encoding="utf-8"
)


def test_ksl_partituur_lyric_number_2() -> None:
    xml = export_mvsa_to_musicxml(
        KSL_MINI, layout="partituur", translit=True
    )
    assert 'lyric number="1"' in xml
    assert 'lyric number="2"' in xml
    assert "<text>Свя</text>" in xml or "<text>Свя" in xml
    assert "<text>Svja</text>" in xml
    assert "<text>Bo</text>" in xml
    assert "<text>zje</text>" in xml












def test_taal_assign_invalid_stem() -> None:
    text = "@taal S=nl\nL: a_ |\nS: do |\n"
    diags = validate_mvsa_text(text)
    assert any(d.code == "MVSA-TAAL" for d in diags)






def test_cli_translit_flags_on_mxl_mscz_pdf_svg() -> None:
    from vsa.cli import _build_mvsa_parser

    p = _build_mvsa_parser()
    for sub in ("mscz", "pdf", "svg"):
        ns = p.parse_args([sub, "x.mvsa", "--translit"])
        assert ns.translit is True
    with pytest.raises(SystemExit):
        p.parse_args(["mscz", "x.mvsa", "--hulptekst"])
