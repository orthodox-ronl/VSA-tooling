"""Score-IR behoudt uitvoeringsaanwijzingen, ook door samenvoegen heen."""

from __future__ import annotations

from pathlib import Path

import pytest

from vsa.mvsa_musicxml import export_mvsa_to_musicxml
from vsa.score_ir import export_mvsa_to_score_ir
from vsa.score_ir_musicxml import score_ir_to_musicxml

EXAMPLES = Path(__file__).resolve().parents[1] / "examples" / "mvsa"

HEAD = "@do F4\n@mode major\n@oct S=0 A=0 T=-1 B=-1\n\n"


def _system(lyrics: str, soprano: str, alto: str | None = None) -> str:
    alto = alto or soprano
    return (
        f"{HEAD}L: {lyrics} |\nS: {soprano} |\nA: {alto} |\n"
        f"T: {alto} |\nB: {alto} |\n"
    )


def _marks(doc: dict, voice: str = "S") -> list[dict]:
    return [
        ev["marks"]
        for measure in doc["measures"]
        for ev in measure["voices"][voice]
        if "marks" in ev
    ]


@pytest.mark.parametrize(
    "token,key,value",
    [
        ("[//]", "caesura", True),
        ("[adem]", "breath", True),
        ("[ferm]", "fermata", True),
    ],
)
def test_after_marks_survive(token: str, key: str, value: object) -> None:
    doc = export_mvsa_to_score_ir(_system(f"stil_ en_{token}", "do_ re_"))
    for voice in "SATB":
        events = doc["measures"][0]["voices"][voice]
        assert events[-1]["marks"][key] == value
        assert "marks" not in events[0]


def test_caesura_duration_survives() -> None:
    doc = export_mvsa_to_score_ir(_system("stil_[//_]", "do_"))
    assert _marks(doc) == [{"caesura": True, "caesuraElm": "_"}]


@pytest.mark.parametrize(
    "token", ["ppp", "pp", "p", "mp", "mf", "f", "ff", "fff"]
)
def test_dynamics_survive_on_soprano(token: str) -> None:
    doc = export_mvsa_to_score_ir(_system(f"[{token}]stil_", "do_"))
    assert _marks(doc) == [{"dynamics": token}]
    # Richtingen staan in de partituur alleen op de sopraan.
    assert _marks(doc, "A") == []


@pytest.mark.parametrize(
    "token,wedge", [("cresc", "crescendo"), ("dim", "diminuendo")]
)
def test_hairpin_start_and_stop_survive(token: str, wedge: str) -> None:
    doc = export_mvsa_to_score_ir(
        _system(f"[{token}]stil_ en_[/{token}]", "do_ re_")
    )
    assert _marks(doc) == [{"wedgeStart": wedge}, {"wedgeStop": True}]


@pytest.mark.parametrize("token,words", [("rit", "rit."), ("atempo", "a tempo")])
def test_tempo_words_survive(token: str, words: str) -> None:
    doc = export_mvsa_to_score_ir(_system(f"[{token}]stil_", "do_"))
    assert _marks(doc) == [{"words": words}]


@pytest.mark.parametrize("slots", ["do&do", "do&re"])
def test_marks_survive_merging_a_melisma(slots: str) -> None:
    """Zelfde toon wordt één noot; andere toon houdt twee noten."""
    doc = export_mvsa_to_score_ir(
        _system("[mf][cresc]a_&_[/cresc][//]", slots)
    )
    events = doc["measures"][0]["voices"]["S"]
    assert events[0]["marks"]["dynamics"] == "mf"
    assert events[0]["marks"]["wedgeStart"] == "crescendo"
    assert events[-1]["marks"]["caesura"] is True
    assert events[-1]["marks"]["wedgeStop"] is True
    assert len(events) == len(set(slots.split("&")))


def test_marks_survive_recite_print_collapse() -> None:
    lyrics = "[p](een twee drie vier vijf zes)[//]"
    doc = export_mvsa_to_score_ir(
        _system(lyrics, "do"), allow_import_sync_errors=False
    )
    events = doc["measures"][0]["voices"]["S"]
    assert events[1]["print"]["breveHead"] is True
    assert events[0]["marks"] == {"dynamics": "p"}
    assert events[-1]["marks"] == {"caesura": True}
    musescore = export_mvsa_to_musicxml(
        _system(lyrics, "do"), layout="partituur"
    )
    assert "<caesura" in musescore
    assert "<p/>" in musescore


def test_tempo_per_measure() -> None:
    text = (
        HEAD
        + '@tempo 60 "Langzaam"\nL: een_ |\nS: do_ |\nA: do_ |\nT: do_ |\n'
        + "B: do_ |\n\nL: twee_ |\nS: do_ |\nA: do_ |\nT: do_ |\nB: do_ |\n"
        + "\n@tempo 96\nL: drie_ |\nS: do_ |\nA: do_ |\nT: do_ |\nB: do_ |\n"
    )
    doc = export_mvsa_to_score_ir(text)
    assert [m.get("tempo") for m in doc["measures"]] == [
        {"bpm": 60, "label": "Langzaam"},
        None,
        {"bpm": 96},
    ]


def _example(name: str) -> dict:
    path = EXAMPLES / name
    return export_mvsa_to_score_ir(path.read_text(encoding="utf-8"))


def test_example_with_all_marks() -> None:
    doc = _example("schilder-aanwijzingen.mvsa")
    marks = _marks(doc)
    found = {key for mark in marks for key in mark}
    assert found == {
        "caesura",
        "caesuraElm",
        "breath",
        "fermata",
        "dynamics",
        "wedgeStart",
        "wedgeStop",
        "words",
    }
    assert {m["dynamics"] for m in marks if "dynamics" in m} >= {
        "ppp",
        "pp",
        "p",
        "mp",
        "mf",
        "f",
        "ff",
        "fff",
    }
    nav = [
        n
        for m in doc["measures"]
        for n in m.get("navigation", [])
        if not n.startswith("pauze")
    ]
    assert sorted(nav) == ["ds_al_fine", "fine", "segno"]
    xml = score_ir_to_musicxml(doc)
    for tag in ("<dynamics>", "<wedge", "<fermata", "<breath-mark", "<segno"):
        assert tag in xml


def test_example_coda_navigation() -> None:
    doc = _example("schilder-coda.mvsa")
    nav = [n for m in doc["measures"] for n in m.get("navigation", [])]
    assert sorted(nav) == ["coda", "ds_al_coda", "segno", "to_coda"]


def test_example_volta() -> None:
    doc = _example("schilder-volta.mvsa")
    endings = [m["ending"] for m in doc["measures"] if "ending" in m]
    assert [e.get("start") for e in endings] == ["1", "2"]
