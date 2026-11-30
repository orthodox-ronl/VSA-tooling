"""``@taal xx`` in ``.vsa``: geen gezongen tekst; andere taal niet translitereren."""

from __future__ import annotations

from pathlib import Path

from vsa.mvsa_kuiser_q1 import apply_q1
from vsa.parser import Parser
from vsa.svg_renderer import SVGRenderer
from vsa.text_export import plain_text_from_vsa
from vsa.transliterate import translit_schriften_for_source
from vsa.validation_runner import validate_file
from vsa.vsa_format import format_vsa_body
from vsa.vsa_kuiser import kuiser_vsa_text

BODY = (
    "[:] {Heer_}, ont-ferm U. [:] *\n"
    "@taal ro\n"
    "[:] {Doam_}ne miluiește. [:] *\n"
    "@taal auto\n"
    "[:] {A_}men. [:] **\n"
)
SOURCE = "---\ntaal: [nl, ro]\ndo: F4\nmode: major\n---\n\n" + BODY


def test_directive_is_not_a_node_and_sets_language() -> None:
    nodes = Parser(BODY).parse().nodes
    texts = "".join(getattr(n, "text", "") for n in nodes)
    assert "@taal" not in texts
    langs = {n.text: n.taal for n in nodes if hasattr(n, "taal")}
    assert langs["Heer"] is None
    assert langs["Doam"] == "ro"
    assert langs["A"] is None


def test_directive_without_final_newline() -> None:
    nodes = Parser("een\n@taal ro").parse().nodes
    assert "".join(n.text for n in nodes) == "een\n"


def test_plain_text_has_no_directive() -> None:
    assert plain_text_from_vsa(SOURCE) == "Heer, ontferm U.\nDoamne miluiește.\nAmen."


def test_translit_schriften_skip_other_language(tmp_path: Path) -> None:
    path = tmp_path / "ro.vsa"
    path.write_text("---\ntaal: [ro]\n---\n\n@taal ro\nDoamne\n", encoding="utf-8")
    assert translit_schriften_for_source(path) == ()


def test_svg_translit_skips_other_language() -> None:
    svg = SVGRenderer(translit=True).render_document(Parser(BODY).parse())
    assert "@taal" not in svg
    assert "Доам" not in svg
    assert "Хиир" in svg


def test_validate_does_not_check_other_language(tmp_path: Path) -> None:
    path = tmp_path / "ro.vsa"
    path.write_text(SOURCE, encoding="utf-8")
    result = validate_file(path)
    assert result.ok, result


def test_format_keeps_directive_on_own_line() -> None:
    assert format_vsa_body(BODY) == BODY


def test_kuiser_keeps_language_list() -> None:
    assert "\ntaal: [nl, ro]\n" in kuiser_vsa_text(SOURCE).text


def test_mvsa_kuiser_keeps_language_list() -> None:
    source = "---\ntaal: [nl, ro]\n---\n\nL: a_ |\nS: do |\n"
    assert "\ntaal: [nl, ro]\n" in apply_q1(source)
