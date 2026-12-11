"""Cijfervorm ``/n`` / ``\\n`` in .vsa en .mvsa (docs/specification/syntax.md)."""

import pytest

from vsa.errors import VSASyntaxError
from vsa.mvsa_parse import is_valid_height_slot
from vsa.mvsa_vsa import degree_delta_to_ehm, start_marker_for_degree
from vsa.parser import Parser
from vsa.pitch_resolver import PitchResolver
from vsa.svg_renderer import SVGRenderer
from vsa.validation_runner import validate_file
from vsa.vsa_format import format_vsa_text
from vsa.vsa_stanzas import extract_stanza_notes


def _heights(source):
    node = Parser(source).parse().nodes[0]
    return getattr(node, "height_modifier", None)


@pytest.mark.parametrize(
    ("digit", "stacked"),
    [
        ("{/1a}", "{/a}"),
        ("{/3a}", "{///a}"),
        ("{\\5a}", "{\\\\\\\\\\a}"),
        ("{#/2a_}", "{#//a_}"),
        ("{/2&\\3a_&~}", "{//&\\\\\\a_&~}"),
        ("[/3:]", "[///:]"),
    ],
)
def test_digit_form_equals_stacked_form(digit, stacked):
    assert _heights(digit) == _heights(stacked)
    def document(s):
        return SVGRenderer().render_document(Parser(s).parse())

    assert document(digit) == document(stacked)


@pytest.mark.parametrize(
    "source", ["{/6a}", "{\\12a}", "{b\\7a}", "[/7:]", "[#/9:]"]
)
def test_jump_above_five_parses_and_renders_number(source):
    heights = _heights(source)
    digits = "".join(ch for ch in heights[0] if ch.isdecimal())
    svg = SVGRenderer().render_document(Parser(source).parse())
    assert f">{digits}</text>" in svg
    assert svg.count("vsa-upper-glyph vsa-glyph-") == 1


def test_pitch_transition_accepts_digit_form():
    node = Parser("[/7:\\2]").parse().nodes[0]
    assert node.from_height_modifier == ["/7"]
    assert node.to_height_modifier == ["\\\\"]


def test_pitch_follows_number_of_steps():
    resolver = PitchResolver.from_metadata({"do": "F4", "mode": "major"})
    resolver.apply_start_marker([])
    pitch = resolver.resolve_ehm("/7")
    assert (pitch.step, pitch.octave) == ("F", 5)


@pytest.mark.parametrize(
    "source",
    [
        "{//3a}",
        "{\\\\3a}",
        "{/&//3a}",
        "{//////a}",
        "{/0a}",
        "{/07a}",
        "{/3}",
        "[//3:]",
        "[//////:]",
        "[/:\\\\2]",
    ],
)
def test_invalid_forms_are_rejected(source):
    with pytest.raises(VSASyntaxError):
        Parser(source).parse()


@pytest.mark.parametrize("token", ["/", "/////", "/7", "\\12", "#\\6", "-"])
def test_mvsa_valid_height_tokens(token):
    assert is_valid_height_slot(token)


@pytest.mark.parametrize("token", ["//3", "\\\\2", "//////", "/0", "/07"])
def test_mvsa_invalid_height_tokens(token):
    assert not is_valid_height_slot(token)


def test_mvsa_vsa_writes_stacked_up_to_five_then_digits():
    assert degree_delta_to_ehm(5) == "/////"
    assert degree_delta_to_ehm(-4, 1.0) == "#\\\\\\\\"
    assert degree_delta_to_ehm(6) == "/6"
    assert start_marker_for_degree(-7) == "[\\7:]"


def test_format_stacks_up_to_five_and_keeps_larger_jumps():
    source = "[/3:] {#/2a}{\\1&/7b_&~} <!-- {/3x} --> [\\6:/2]\n# {/3y}\n"
    out = format_vsa_text(source).text
    assert "[///:] {#//a}{\\&/7b_&~}" in out
    assert "[\\6://]" in out
    assert format_vsa_text(out).text == out


def test_format_leaves_comments_untouched():
    out = format_vsa_text("{/2a} <!-- {/3x} -->\n").text
    assert out.startswith("{//a}")
    assert format_vsa_text(out).changed is False


@pytest.mark.parametrize("source", ["{//3a}\n", "[//////:] a\n", "[/:\\0] a\n"])
def test_validate_explains_invalid_height(tmp_path, monkeypatch, source):
    monkeypatch.setenv("VSA_VALIDATE_NO_REWRITE", "1")
    path = tmp_path / "x.vsa"
    path.write_text(source, encoding="utf-8")
    codes = [m.code for m in validate_file(path).messages]
    assert codes == ["VSA-SYNTAX-INVALID-HEIGHT"]


@pytest.mark.parametrize(
    ("body", "alters"),
    [
        ("[b/:] la la {/a}", [-1, -1, 0]),
        ("[#-:] la {-a} {/a}", [1, 1, 0]),
        ("[b/6:] la {\\a}", [-1, 0]),
        ("[:] la [:b/] la {-a}", [0, -1, -1]),
        ("[:] la {/a} [b/:] la", [0, 0, 0]),
    ],
)
def test_accidental_in_opening_marker_sounds(body, alters):
    text = f"---\ndo: C4\nmode: major\n---\n\n{body}\n"
    notes = [n for stanza in extract_stanza_notes(text) for n in stanza]
    assert [int(n.pitch.alter) for n in notes] == alters
