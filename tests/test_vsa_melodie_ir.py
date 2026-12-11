"""``.vsa`` → eenstemmig notenbeeld (O35, O36)."""

from __future__ import annotations

from pathlib import Path

from vsa.eigen_svg import export_vsa_to_eigen_svg
from vsa.vsa_melodie_ir import export_vsa_to_score_ir

BRON = """---
titel: Proef
taal: nl
do: F4
mode: major
---

<!-- commentaar telt niet -->
refrein [:] Door de {/ge}{/be_}den. [:]

<!-- nog een -->
2. [:] Be-lijd {/de} {/Heer}. [:]  refrein
"""


def _bron(tmp_path: Path, tekst: str = BRON) -> Path:
    path = tmp_path / "proef.vsa"
    path.write_text(tekst, encoding="utf-8")
    return path


def _woorden(measure: dict) -> list[str]:
    return [s["text"] for ly in measure["lyrics"] for s in ly["syllables"]]


def test_regel_per_bronregel_en_alleen_melodie(tmp_path: Path) -> None:
    doc = export_vsa_to_score_ir(_bron(tmp_path))
    een, twee = doc["measures"]
    assert _woorden(een) == ["Door", "de", "ge", "be", "den."]
    assert _woorden(twee) == ["Be", "lijd", "de", "Heer."]
    # Elke bronregel een eigen maat; de renderer zet korte maten samen op een regel.
    assert "newSystem" not in twee
    assert all(not m["voices"][v] for m in doc["measures"] for v in "ATB")
    assert [c["text"] for c in een["cues"]] == ["refrein"]
    assert [(c["text"], c["anchor"]) for c in twee["cues"]] == [
        ("2.", "measure-start"),
        ("refrein", "measure-end"),
    ]


def test_lange_regel_breekt_af_zonder_maatstreep(tmp_path: Path) -> None:
    regel = "[:] " + "heer ontferm u over ons, " * 5 + "{/amen}. [:]"
    doc = export_vsa_to_score_ir(_bron(tmp_path, f"---\ndo: F4\n---\n\n{regel}\n"))
    stijlen = [m["bar"]["right"] for m in doc["measures"]]
    assert len(stijlen) > 1
    assert set(stijlen[:-1]) == {"none"}
    assert stijlen[-1] != "none"


def test_eenstemmig_beeld_heeft_een_balk(tmp_path: Path) -> None:
    for view in ("notes", "vsa-notes"):
        svg = export_vsa_to_eigen_svg(
            _bron(tmp_path), tmp_path / f"{view}.svg", view=view
        ).read_text(encoding="utf-8")
        assert 'data-staff="treble"' in svg
        assert 'data-staff="bass"' not in svg
        assert 'class="bracket"' not in svg
        assert ">refrein</text>" in svg


def test_achtste_blijft_achtste(tmp_path: Path) -> None:
    bron = "---\ndo: F4\n---\n\n[/:] {/het.} {/Ont.}{/sla}pen {/&\\rei.&.} [:]\n"
    doc = export_vsa_to_score_ir(_bron(tmp_path, bron))
    elms = [n["duration"]["elm"] for m in doc["measures"] for n in m["voices"]["S"]]
    assert elms[:2] == [".", "."]
    assert elms[-2:] == [".", "."]


def test_bogen_auto_kan_onder(tmp_path: Path) -> None:
    bron = "---\ndo: F4\n---\n\n[/:] {/&/aan.&.}{/&\\schou}{\\wend_} [:]\n"
    path = _bron(tmp_path, bron)
    boven = export_vsa_to_eigen_svg(path, tmp_path / "b.svg", bogen="boven").read_text(
        encoding="utf-8"
    )
    auto = export_vsa_to_eigen_svg(path, tmp_path / "a.svg", bogen="auto").read_text(
        encoding="utf-8"
    )
    assert 'class="melisma-slur"' in boven
    assert 'data-kant="onder"' not in boven
    assert 'data-kant="onder"' in auto


def test_bogen_default_lage_melisma_onder_schuift_tekst(tmp_path: Path) -> None:
    import re

    # Lage melisma (F-G): onder past alleen als de tekst omlaag gaat.
    bron = "---\ndo: F4\n---\n\n[/:] {\\&/In}{/U} [:]\n"
    path = _bron(tmp_path, bron)
    onder = export_vsa_to_eigen_svg(path, tmp_path / "o.svg").read_text(encoding="utf-8")
    auto = export_vsa_to_eigen_svg(path, tmp_path / "a.svg", bogen="auto").read_text(
        encoding="utf-8"
    )
    assert 'data-kant="onder"' in onder
    assert 'data-kant="onder"' not in auto

    def hoogte(svg: str) -> float:
        return float(re.search(r'viewBox="0 0 [\d.]+ ([\d.]+)"', svg).group(1))

    assert hoogte(onder) > hoogte(auto)
