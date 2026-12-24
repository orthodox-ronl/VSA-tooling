"""Contract afspeelpartituur (AP1-AP3): docs/formats/afspeelpartituur.md.

Deze tests bewaken de tooling-kant. De speler-kant (kleuren, een balk bij
eenstemmig) staat in de bibliotheek: tests/test_oefenspeler_afspeelpartituur.py.
"""

from __future__ import annotations

import html
import re
from pathlib import Path

import pytest

from vsa.eigen_svg import export_mvsa_to_eigen_svg
from vsa.mvsa_recite import recite_per_lettergreep
from vsa.score_ir import export_mvsa_to_score_ir

ROOT = Path(__file__).resolve().parents[1]
CORIB = ROOT / "examples" / "bug-cases" / "corib"

# Stukken met een recite die midden in een woord begint (AP2), en stukken met
# bogen en balken (AP1).
AP2_STUKKEN = [
    ROOT / "tests" / "fixtures" / "afspeelpartituur" / "kondak-zondag-toon-2-groningen.vsa.mvsa",
    ROOT / "examples" / "mvsa" / "wij-hebben" / "wij-hebben-het-ware-licht-default-hemelum.import.mvsa",
]
AP1_STUKKEN = sorted(CORIB.glob("*.mvsa")) + AP2_STUKKEN + [
    ROOT / "examples" / "mvsa" / "alleluia-toon-1.mvsa",  # balken
    ROOT / "examples" / "bug-cases" / "alleluia-9b-toon-3-vokn.mvsa",  # balken en bindingen
]


def _svg(pad: Path, tmp_path: Path, *, per_lettergreep: bool) -> str:
    uit = tmp_path / f"{pad.stem}.{int(per_lettergreep)}.svg"
    export_mvsa_to_eigen_svg(pad, uit, recite_per_lettergreep=per_lettergreep)
    return uit.read_text(encoding="utf-8")


@pytest.mark.parametrize("per_lettergreep", [True, False])
def test_ap1_bogen_en_balken_dragen_hun_stem(tmp_path: Path, per_lettergreep: bool) -> None:
    """AP1 (tooling-kant): de speler kleurt op ``data-voice``; zonder dat blijft een boog zwart."""
    gezien = {"melisma-slur": 0, "tie": 0, "beam": 0}
    for pad in AP1_STUKKEN:
        svg = _svg(pad, tmp_path, per_lettergreep=per_lettergreep)
        for soort in gezien:
            for tag in re.findall(rf'<(?:path|line) class="{soort}"[^>]*>', svg):
                gezien[soort] += 1
                assert re.search(r' data-voice="[SATB]"', tag), f"{pad.name}: {soort} zonder data-voice: {tag[:120]}"
    # Een test die niets vindt, bewaakt niets.
    assert all(n > 0 for n in gezien.values()), gezien


def _lettergreepsoorten(pad: Path) -> list[tuple[str, str | None, bool]]:
    """Per lyric in leesvolgorde: (tekst, syllabic, recite)."""
    with recite_per_lettergreep(True):
        doc = export_mvsa_to_score_ir(pad.read_text(encoding="utf-8"), title=pad.stem, source_path=pad)
    uit: list[tuple[str, str | None, bool]] = []
    for maat in doc["measures"]:
        for lyric in maat.get("lyrics") or []:
            eerste = (lyric.get("syllables") or [{}])[0]
            uit.append((eerste.get("text"), eerste.get("syllabic"), bool(lyric.get("recite"))))
    return uit


def _rijen(svg: str) -> list[list[tuple[str, str]]]:
    """Per systeem de bovenste tekstrij, op x gesorteerd: ('l', lettergreep) of ('h', '-')."""
    rijen: list[list[tuple[str, str]]] = []
    for blok in re.split(r'<g class="system"', svg)[1:]:
        per_y: dict[int, list[tuple[float, str, str]]] = {}
        for m in re.finditer(r'<text class="(lyric(?: spacer-lyric)?|hyphen)"([^>]*)>([^<]*)</text>', blok):
            soort, attrs, tekst = m.groups()
            x = float(re.search(r' x="([-\d.]+)"', attrs).group(1))
            y = float(re.search(r' y="([-\d.]+)"', attrs).group(1))
            per_y.setdefault(round(y), []).append((x, "h" if soort == "hyphen" else "l", html.unescape(tekst)))
        if per_y:
            rijen.append([(k, t) for _, k, t in sorted(per_y[min(per_y)])])
    return rijen


def _ontbrekende_streepjes(pad: Path, tmp_path: Path, *, per_lettergreep: bool) -> tuple[list[str], int]:
    """(lettergreepmeldingen zonder streepje, aantal controles) voor recite-begin midden in een woord."""
    ir = _lettergreepsoorten(pad)
    rijen = _rijen(_svg(pad, tmp_path, per_lettergreep=per_lettergreep))
    tekst_svg = [t for rij in rijen for k, t in rij if k == "l"]
    assert tekst_svg == [t for t, _, _ in ir], f"{pad.name}: tekening en Score-IR lopen niet gelijk"
    mis: list[str] = []
    controles = 0
    idx = -1
    for ri, rij in enumerate(rijen):
        streepje_ervoor = False
        for j, (soort, _) in enumerate(rij):
            if soort == "h":
                streepje_ervoor = True
                continue
            idx += 1
            tekst, syllabic, recite = ir[idx]
            begin_recite = recite and idx > 0 and not ir[idx - 1][2]
            if begin_recite and syllabic in ("middle", "end"):
                controles += 1
                aan_systeemeinde = j == 0 and ri > 0 and rijen[ri - 1] and rijen[ri - 1][-1][0] == "h"
                if not (streepje_ervoor or aan_systeemeinde):
                    mis.append(f"{pad.name}: '{tekst}' ({syllabic}) mist een streepje")
            streepje_ervoor = False
    return mis, controles


@pytest.mark.parametrize("per_lettergreep", [True, False])
def test_ap2_streepje_voor_recite_die_midden_in_een_woord_begint(tmp_path: Path, per_lettergreep: bool) -> None:
    mis: list[str] = []
    controles = 0
    for pad in AP2_STUKKEN:
        m, c = _ontbrekende_streepjes(pad, tmp_path, per_lettergreep=per_lettergreep)
        mis += m
        controles += c
    assert not mis, "\n".join(mis)
    # Een test zonder gevallen bewaakt niets.
    assert controles >= 4, controles
