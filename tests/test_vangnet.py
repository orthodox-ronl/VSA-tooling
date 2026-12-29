"""Vangnet voor de beheerder (docs/specification/error-handling.md, F1-F10)."""

from __future__ import annotations

import argparse
import zipfile

import pytest

from vsa import vangnet


@pytest.fixture(autouse=True)
def _schone_omgeving(monkeypatch):
    for naam in ("VSA_TRACE", "BIEB_TRACE", "VSA_VERBOSE"):
        monkeypatch.delenv(naam, raising=False)


def _gooi(exc: BaseException):
    def handler():
        raise exc

    return handler


def test_geslaagd_commando_geeft_eigen_exitcode():
    assert vangnet.run(lambda: 3, command="mxl", argv=[]) == 3
    assert vangnet.run(lambda: None, command="mxl", argv=[]) == 0


def test_ctrl_c_geen_traceback(capsys):
    code = vangnet.run(_gooi(KeyboardInterrupt()), command="mxl", argv=[])

    uit = capsys.readouterr().err
    assert code == 130
    assert "Afgebroken met Ctrl+C" in uit
    assert "Traceback" not in uit


def test_onverwachte_fout_met_oplossing_en_zonder_techniek(capsys):
    code = vangnet.run(_gooi(KeyError("slot")), command="mvsa", argv=[])

    uit = capsys.readouterr().err
    assert code == 1
    assert "VSA-TOOL-ONVERWACHT" in uit
    assert "Oplossing:" in uit
    assert "KeyError" not in uit
    assert "Traceback" not in uit


def test_verbose_toont_technische_oorzaak(capsys):
    vangnet.run(_gooi(KeyError("slot")), command="mvsa", argv=["--verbose"])

    assert "Technisch: KeyError" in capsys.readouterr().err


def test_trace_alleen_op_uitdrukkelijk_verzoek(capsys, monkeypatch):
    monkeypatch.setenv("VSA_TRACE", "1")

    vangnet.run(_gooi(KeyError("slot")), command="mvsa", argv=[])

    assert "Traceback" in capsys.readouterr().err


def test_verkeerde_tekencodering_noemt_bestand_regel_en_kolom(
    tmp_path, monkeypatch, capsys
):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "x.mvsa").write_bytes(b"eerste\nab\xff\n")

    def handler():
        (tmp_path / "x.mvsa").read_text(encoding="utf-8")

    code = vangnet.run(handler, command="mvsa", argv=["score-ir", "x.mvsa"])

    uit = capsys.readouterr().err
    assert code == 1
    assert uit.startswith("x.mvsa:2:3: VSA-TOOL-CODERING")
    assert "UTF-8" in uit


def test_kapot_archief(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "kapot.mxl").write_bytes(b"geen zip")

    def handler():
        zipfile.ZipFile(tmp_path / "kapot.mxl")

    vangnet.run(handler, command="mxl", argv=["validate", "kapot.mxl"])

    uit = capsys.readouterr().err
    assert uit.startswith("kapot.mxl: VSA-TOOL-ARCHIEF")
    assert "not a zip" not in uit


def test_ontbrekend_bestand(tmp_path, capsys):
    def handler():
        (tmp_path / "weg.vsa").read_text()

    vangnet.run(handler, command="vsa", argv=[])

    uit = capsys.readouterr().err
    assert "VSA-TOOL-NIET-GEVONDEN" in uit
    assert "weg.vsa" in uit


def test_ontbrekend_zonder_bestandsnaam_noemt_wat_en_wie(capsys):
    def handler():
        raise FileNotFoundError("catalogusmap ontbreekt: catalogus/a/b")

    vangnet.run(handler, command="check_x", argv=[])

    uit = capsys.readouterr().err
    assert "'check_x'" in uit
    assert "catalogusmap ontbreekt: catalogus/a/b" in uit


def test_commandofout_in_het_nederlands(capsys):
    def handler():
        parser = argparse.ArgumentParser(prog="mxl")
        parser.parse_args(["--dry-run"])

    with pytest.raises(SystemExit) as info:
        vangnet.run(handler, command="mxl", argv=["--dry-run"])

    uit = capsys.readouterr().err
    assert info.value.code == 2
    assert "Onbekende optie of extra argument: --dry-run" in uit
    assert "mxl -h" in uit


def test_argparse_na_afloop_weer_gewoon():
    origineel = argparse.ArgumentParser.error

    vangnet.run(lambda: 0, command="mxl", argv=[])

    assert argparse.ArgumentParser.error is origineel


@pytest.mark.parametrize(
    ("engels", "verwacht"),
    [
        ("the following arguments are required: path", "Er ontbreekt: path"),
        ("argument -o: expected one argument", "Na -o hoort een waarde."),
        (
            "argument cmd: invalid choice: 'x' (choose from 'a', 'b')",
            "Ongeldige keuze 'x' bij cmd. Kies uit: 'a', 'b'",
        ),
    ],
)
def test_vertaal_argparse(engels, verwacht):
    assert vangnet.vertaal_argparse(engels) == verwacht


def test_pad_blijft_volledig_en_kort_deel_valt_op(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    pad = tmp_path / "content-source" / "input" / "_werk" / "a.mvsa"

    kaal = vangnet.toon_pad(pad, 7)
    gekleurd = vangnet.toon_pad(pad, 7, kleur=True)

    assert kaal == str(pad.relative_to(tmp_path)) + ":7"
    zonder_codes = gekleurd
    for code in (vangnet._DIM, vangnet._OPVALLEND, vangnet._UIT):
        zonder_codes = zonder_codes.replace(code, "")
    assert zonder_codes == kaal
    kort = str(pad.relative_to(tmp_path / "content-source")) + ":7"
    assert f"{vangnet._OPVALLEND}{kort}{vangnet._UIT}" in gekleurd


@pytest.mark.parametrize(
    ("pad", "kort"),
    [
        ("content-source\\catalogus\\kondak\\a.mvsa", "kondak\\a.mvsa"),
        ("content-source/input/_werk/a.mvsa", "input/_werk/a.mvsa"),
        ("elders/map/a.mvsa", "a.mvsa"),
        ("a.mvsa", "a.mvsa"),
    ],
)
def test_splits_pad(pad, kort):
    voor, staart = vangnet._splits_pad(pad)

    assert staart == kort
    assert voor + staart == pad
