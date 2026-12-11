"""``vsa svg --translit-alleen``: transliteratie op de plaats van de brontekst."""

from __future__ import annotations

import re

import pytest

from vsa.cli import main
from vsa.parser import Parser
from vsa.svg_renderer import SVGRenderer
from vsa.transliterate import transliterate_document


def _texts(svg: str) -> list[str]:
    return re.findall(r"<text\b[^>]*>([^<]*)</text>", svg)


def _render(body: str, modus: str) -> str:
    return SVGRenderer().render_document(transliterate_document(Parser(body).parse(), modus))


def test_vervangt_brontekst_zonder_tweede_regel() -> None:
    svg = _render(r"Heer {\Moe_}der", "cyrl")
    assert "vsa-translit-text" not in svg
    joined = "".join(_texts(svg))
    assert "Хиир" in joined
    assert not re.search("[A-Za-z]", joined)


def test_zachte_streepjes_weg_harde_blijft() -> None:
    texts = _texts(_render("be-scherm-ster mede=eeuwige", "cyrl"))
    assert "бесхермстер" in texts
    assert "меде-ейувихе" in texts


def test_tekst_in_gevraagd_schrift_blijft_gelijk() -> None:
    doc = Parser(r"{\Свя} Heer").parse()
    assert transliterate_document(doc, "latn").nodes[0].text == "Svja"
    assert "Heer" in "".join(_texts(_render(r"{\Свя} Heer", "latn")))


def test_both_kan_niet_vervangen() -> None:
    with pytest.raises(ValueError):
        transliterate_document(Parser("Heer").parse(), "both")


def test_cli_schrijft_translit_sibling(tmp_path) -> None:
    source = tmp_path / "lied.vsa"
    source.write_text("---\ntitel: Lied\ntaal: nl\n---\nHeer\n", encoding="utf-8")
    code = main(
        ["svg", str(source), "--translit-modus", "cyrl", "--translit-alleen", "--allow-noncanonical"]
    )
    assert code == 0
    svg = (tmp_path / "lied.vsa.translit-cyrl.svg").read_text(encoding="utf-8")
    assert "Хиир" in svg
    assert "Heer" not in svg


def test_cli_zonder_modus_is_fout(tmp_path, capsys) -> None:
    source = tmp_path / "lied.vsa"
    source.write_text("Heer\n", encoding="utf-8")
    assert main(["svg", str(source), "--translit-alleen"]) == 1
    assert "--translit-modus" in capsys.readouterr().err
