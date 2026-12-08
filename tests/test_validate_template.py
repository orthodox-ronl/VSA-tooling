"""``vsa validate`` meldt wat ``vsa mvsa`` weigert, zonder te schrijven."""

from __future__ import annotations

from pathlib import Path

from vsa.validation_runner import validate_path

_KOP = "---\nsoort: tropaar\ntoon: 4\ndo: F4\nmode: major\ntaal: nl\n---\n\n"
_REGELS = [
    "[//:] Gij zijt de Eerst-ge-roe-pe-ne der A{pos_}{/te_}{\\len_},",
    "{/en} de broe-der van {Pe_}{\\tros_}.",
    "Bid daar-om, hei-li-ge An-dre-as, tot de {Mees_}ter {/van} het heel{\\al_},",
    "{/om} aan de we-reld vre-de te {schen__}{\\ken_}, //",
    "en aan on-ze zie-len de gro-te ge{-&\\na_&_}{/de_}. [//:]",
]


def _bron(tmp_path: Path, regels: list[str]) -> Path:
    pad = tmp_path / "hemelum" / "tropaar-proef-toon-4-hemelum.vsa"
    pad.parent.mkdir(parents=True)
    pad.write_text(_KOP + "\n".join(regels) + "\n", encoding="utf-8")
    return pad


def _template_fouten(pad: Path):
    result = validate_path(pad, template_check=True)
    return [m for m in result.messages if m.category == "template"]


def test_passende_bron_geeft_geen_melding_en_schrijft_niets(tmp_path):
    pad = _bron(tmp_path, _REGELS)
    assert _template_fouten(pad) == []
    assert sorted(p.name for p in pad.parent.iterdir()) == [pad.name]


def test_ingesprongen_regels_worden_genoemd(tmp_path):
    pad = _bron(tmp_path, [_REGELS[0]] + ["  " + r for r in _REGELS[1:]])
    (fout,) = _template_fouten(pad)
    assert fout.severity == "error"
    assert "Regel 10 t/m 13 beginnen met spaties" in fout.hint_nl
    assert sorted(p.name for p in pad.parent.iterdir()) == [pad.name]


def test_zonder_template_check_blijft_validate_file_zoals_het_was(tmp_path):
    pad = _bron(tmp_path, [_REGELS[0]] + ["  " + r for r in _REGELS[1:]])
    assert [m for m in validate_path(pad).messages if m.category == "template"] == []
