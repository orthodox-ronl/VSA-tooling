"""Eigen muziekrenderer: uitvoeringsaanwijzingen, sprongtekens en volta (O26–O33)."""

from __future__ import annotations

import re
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest

from vsa.bravura_glyphs import GLYPHS
from vsa.eigen_marks import collapse_cue_lines
from vsa.eigen_svg import SP, render_score_ir_svg, soprano_vsa_plan
from vsa.score_ir import export_mvsa_to_score_ir

EXAMPLES = Path(__file__).resolve().parents[1] / "examples" / "mvsa"


def _doc(name: str) -> dict:
    text = (EXAMPLES / name).read_text(encoding="utf-8")
    return export_mvsa_to_score_ir(text, title=name)


def _render(name: str, view: str = "notes", **kwargs) -> str:
    return render_score_ir_svg(_doc(name), view=view, **kwargs)


def _count(svg: str, css: str) -> int:
    return len(re.findall(rf'class="{css}"', svg))


def _systems(svg: str) -> list[str]:
    return re.split(r'<g class="system"', svg)[1:]


def _treble_top(system: str) -> float:
    return min(
        float(y)
        for y in re.findall(
            r'class="staff" data-staff="treble"[^>]*y1="([-0-9.]+)"', system
        )
    )


@pytest.mark.parametrize("view", ["notes", "vsa-notes"])
def test_o26_all_marks_are_drawn(view: str) -> None:
    svg = _render("schilder-aanwijzingen.mvsa", view)
    assert _count(svg, "dynamic") == 8  # p mp mf ff f fff ppp pp
    assert _count(svg, "hairpin") >= 2
    assert _count(svg, "fermata above") == 2
    assert _count(svg, "fermata below") == 2
    assert _count(svg, "caesura") == 8  # vier plekken, twee balken
    assert _count(svg, "breath") == 4  # twee plekken, twee balken
    assert ">rit.<" in svg and ">a tempo<" in svg
    assert ">Langzaam<" in svg and ">Andante<" in svg and ">Vlug<" in svg
    assert ">Fine<" in svg and ">D.S. al Fine<" in svg
    assert _count(svg, "nav-sign segno") == 1


def test_o26_bare_vsa_view_shows_no_marks() -> None:
    svg = _render("schilder-aanwijzingen.mvsa", "vsa")
    for css in ("dynamic", "hairpin", "caesura", "tempo-mark", "nav-mark"):
        assert _count(svg, css) == 0
    assert "Laat ons bidden" in svg


def test_o26_nothing_new_without_marks() -> None:
    text = "@do F4\n@mode major\nL: a_ |\nS: do_ |\nA: do_ |\nT: do_ |\nB: do_ |\n"
    svg = render_score_ir_svg(export_mvsa_to_score_ir(text, title="kaal"))
    for css in ("dynamic", "hairpin", "fermata above", "caesura", "tempo-mark"):
        assert _count(svg, css) == 0
    assert "source-sans-3" not in svg and "font-weight:600" not in svg


def test_o26_dynamics_stay_above_the_treble_staff() -> None:
    for system in _systems(_render("schilder-aanwijzingen.mvsa")):
        top = _treble_top(system)
        for y in re.findall(
            r'class="dynamic" d="[^"]*"[^>]*translate\([-0-9.]+,([-0-9.]+)\)', system
        ):
            assert float(y) < top


def test_o26_cue_moves_up_when_a_mark_is_below_it() -> None:
    system = _systems(_render("schilder-aanwijzingen.mvsa"))[0]
    cue_y = float(re.search(r'class="cue"[^>]*y="([-0-9.]+)"', system).group(1))
    _d, _x0, _y0, _x1, top_units = GLYPHS["dynamicPiano"]
    dyn_y = float(
        re.search(
            r'class="dynamic"[^>]*translate\([-0-9.]+,([-0-9.]+)\)', system
        ).group(1)
    )
    assert cue_y < dyn_y - top_units * SP / 250.0


def test_o28_hairpin_continues_on_the_next_system() -> None:
    text = """\
@do F4
@mode major
L: [cresc]a_ b_ |
S: do_ re_ |
A: do_ do_ |
T: do_ do_ |
B: do_ do_ |

@nieuw-systeem
L: c_ d_[/cresc] ||
S: mi_ re_ ||
A: do_ do_ ||
T: do_ do_ ||
B: do_ do_ ||
"""
    svg = render_score_ir_svg(export_mvsa_to_score_ir(text, title="speld"))
    systems = _systems(svg)
    assert len(systems) == 2
    assert all('data-kind="crescendo"' in s for s in systems)


def test_o32_coda_signs_and_texts() -> None:
    svg = _render("schilder-coda.mvsa")
    assert _count(svg, "nav-sign segno") == 1
    assert _count(svg, "nav-sign coda") == 1
    assert ">To Coda<" in svg and ">D.S. al Coda<" in svg


def test_o33_voltas_share_a_height_and_only_the_first_closes() -> None:
    svg = _render("schilder-volta.mvsa")
    paths = re.findall(r'class="volta" data-number="(\d)" d="([^"]+)"', svg)
    assert [number for number, _d in paths] == ["1", "2"]
    first, second = (d for _n, d in paths)
    assert first.count("V") == 2  # haak aan begin en eind (herhaalteken)
    assert second.count("V") == 1  # open eind
    heights = {re.search(r"V ([-0-9.]+) H", d).group(1) for d in (first, second)}
    assert len(heights) == 1
    assert ">1.<" in svg and ">2.<" in svg


def _first_mark_per_measure(name: str) -> dict[int, str]:
    marks, _underlines = soprano_vsa_plan(_doc(name))
    first: dict[int, str] = {}
    for measure_i, index, token, _glyph in marks:
        if index == 0:
            first[measure_i] = token
    return first


def test_o34_second_ending_counts_from_before_the_first_ending() -> None:
    # "der" is a'; de tweede volta begint op g': één trap omlaag.
    assert _first_mark_per_measure("schilder-volta.mvsa")[2] == "\\"


def test_o34_coda_counts_from_the_to_coda_measure() -> None:
    # Bij To Coda klinkt a'; de coda begint op f': twee trappen omlaag.
    assert _first_mark_per_measure("schilder-coda.mvsa")[2] == "\\2"


def _cue_texts(text: str) -> list[str]:
    import copy

    doc = copy.deepcopy(_doc("schilder-aanwijzingen.mvsa"))
    for measure in doc["measures"]:
        measure["cues"] = []
    doc["measures"][1]["cues"] = [{"text": text}]
    svg = render_score_ir_svg(doc, view="notes")
    return re.findall(r'class="cue"[^>]*>([^<]*)<', svg)


def test_o7a_short_two_line_cue_collapses_to_one_line() -> None:
    assert _cue_texts("Zingt men\n...driemaal") == ["Zingt men ...driemaal"]


def test_o7a_long_two_line_cue_stays_on_two_lines() -> None:
    lang = "Een heel lange aanwijzing tekst hier\n...en nog een heel lange tweede regel erbij"
    assert len(_cue_texts(lang)) == 2


def test_o7a_collapse_function_needs_room() -> None:
    width = lambda t: 10.0 * len(t)  # noqa: E731
    assert collapse_cue_lines(["ab", "cd"], 100.0, width) == ["ab cd"]
    assert collapse_cue_lines(["ab", "cd"], 50.0, width) == ["ab", "cd"]
    assert collapse_cue_lines(["ab"], 5.0, width) == ["ab"]


def test_o7a_cue_may_run_into_following_measures_without_cue() -> None:
    import copy

    tekst = ("Aanwijzing woord " * 8)[:30] + "\n...en verder"
    doc = copy.deepcopy(_doc("schilder-aanwijzingen.mvsa"))
    for measure in doc["measures"]:
        measure["cues"] = []
    doc["measures"][1]["cues"] = [{"text": tekst}]
    vrij = re.findall(r'class="cue"[^>]*>([^<]*)<', render_score_ir_svg(doc, view="notes"))
    assert len(vrij) == 1  # volgende maten zonder cue: één regel
    doc["measures"][2]["cues"] = [{"text": "Koor"}]
    bezet = re.findall(r'class="cue"[^>]*>([^<]*)<', render_score_ir_svg(doc, view="notes"))
    assert len(bezet) == 3  # volgende maat heeft eigen cue: twee regels + Koor


def test_herhaalaantal_staat_groot_boven_de_herhaalstreep() -> None:
    blok = "@blok {n}\nL: a_ |\nS: do |\nA: do |\nT: do |\nB: do |\n"
    bron = "@do F4\n@mode major\n@speelplan 1, 1, 1\n" + blok.format(n=1)
    svg = render_score_ir_svg(export_mvsa_to_score_ir(bron, title="drie"), view="notes")
    assert re.search(r'class="repeat-count"[^>]*font-weight:bold[^>]*>3×<', svg)
    assert 'data-style="repeat-end"' in svg
    ET.fromstring(svg)  # geldige SVG: geen dubbele attributen
    assert _count(svg, "repeat-count") == 1


def test_gewone_herhaling_krijgt_geen_aantal() -> None:
    bron = (
        "@do F4\n@mode major\n@speelplan 1, 1\n"
        "@blok 1\nL: a_ |\nS: do |\nA: do |\nT: do |\nB: do |\n"
    )
    svg = render_score_ir_svg(export_mvsa_to_score_ir(bron, title="twee"), view="notes")
    assert _count(svg, "repeat-count") == 0
