"""O38/O39: eenstemmige standaardnotatie (stokken, bogen) en ``systemen``."""

from __future__ import annotations

import re

from vsa.eigen_svg import render_score_ir_svg, render_score_ir_svg_systemen
from vsa.score_ir import export_mvsa_to_score_ir

# do = F4: do/re/mi onder de middelste lijn (B4), sol/la erop/erboven.
TEKST = """\
@do F4
@mode major
@sectie x
L: a b.&. c.&. d ||
S: do re&mi sol&la la ||
"""


def _svg(**kw) -> str:
    doc = export_mvsa_to_score_ir(TEKST, title="eenstemmig")
    return render_score_ir_svg(doc, view="notes", system_width=None, **kw)


def _stok(svg: str, index: int) -> str:
    m = re.search(rf'class="stem stem-(up|down) voice-S"[^>]*data-index="{index}"', svg)
    assert m, f"geen stok voor index {index}"
    return m.group(1)


def test_standaard_stokken_volgen_middelste_lijn() -> None:
    svg = _svg(stokken="standaard")
    assert _stok(svg, 0) == "up"  # do (F4)
    assert _stok(svg, 4) == "down"  # la (D5)
    assert _stok(svg, 2) == "up"  # mi (A4), balk met re


def test_omhoog_is_default_voor_mvsa() -> None:
    svg = _svg()
    assert "stem-down" not in svg


def test_standaard_bogen_aan_de_kopkant() -> None:
    svg = _svg(stokken="standaard", bogen="standaard")
    bogen = re.findall(r'<path class="melisma-slur"[^>]*>', svg)
    assert len(bogen) == 2
    # re&mi: stokken omhoog → boog onder; sol&la: stokken omlaag → boven.
    assert 'data-kant="onder"' in bogen[0]
    assert 'data-kant="onder"' not in bogen[1]


def test_systemen_zoekt_regelbreedte() -> None:
    doc = export_mvsa_to_score_ir(
        "@do F4\n@mode major\n@sectie x\n"
        + "L: " + " | ".join(["a b c d"] * 8) + " ||\n"
        + "S: " + " | ".join(["do re mi fa"] * 8) + " ||\n",
        title="acht maten",
    )
    for n in (2, 4):
        svg = render_score_ir_svg_systemen(doc, n, view="notes")
        assert svg.count('<g class="system"') == n


def test_mvsa_meerstemmig_geen_extra_ruimte_door_o38() -> None:
    """O38 geldt alleen eenstemmig: een tie onder de alt mag mvsa niet verschuiven."""
    from pathlib import Path

    from vsa.eigen_svg import DEFAULT_SYSTEM_WIDTH, _render_score_ir_pass

    bron = Path(__file__).resolve().parents[1] / "examples/bug-cases/corib/alleluia-toon-2.mvsa"
    doc = export_mvsa_to_score_ir(bron.read_text(encoding="utf-8"), title="t", source_path=bron)
    een_pass = _render_score_ir_pass(
        doc, "notes", system_width=DEFAULT_SYSTEM_WIDTH, bogen_modus="boven"
    )
    assert render_score_ir_svg(doc, view="notes") == een_pass


def test_balken_per_lettergreep() -> None:
    """O40: twee achtsten op twee lettergrepen: vlaggen; binnen een melisma: balk."""
    tekst = "@do F4\n@mode major\n@sectie x\nL: a. b. c.&. d ||\nS: do re mi&fa sol ||\n"
    doc = export_mvsa_to_score_ir(tekst, title="balken")
    tel = render_score_ir_svg(doc, view="notes", system_width=None, balken="tel")
    lg = render_score_ir_svg(doc, view="notes", system_width=None, balken="lettergreep")
    assert tel.count('class="beam"') == 2
    assert 'class="flag"' not in tel
    assert lg.count('class="beam"') == 1
    assert lg.count('class="flag"') == 2
