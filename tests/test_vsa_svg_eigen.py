"""``vsa svg --engine eigen``: eenstemmige partituur met de eigen muziekrenderer."""

from __future__ import annotations

from vsa.cli import main

BRON = "---\ntitel: Lied\ntaal: nl\ndo: F4\n---\n{/Heer} {\\ont}{/fer}{\\me_} U.\n"


def _bron(tmp_path):
    source = tmp_path / "lied.vsa"
    source.write_text(BRON, encoding="utf-8")
    return source


def test_eigen_schrijft_sibling_notes(tmp_path) -> None:
    source = _bron(tmp_path)
    assert main(["svg", str(source), "--engine", "eigen", "--allow-noncanonical"]) == 0
    out = tmp_path / "lied.vsa.eigen-notes.svg"
    assert out.read_text(encoding="utf-8").lstrip().startswith("<")
    assert not (tmp_path / "lied.vsa.svg").exists()
    # Geen products-meta: de eigen partituur is geen standaardproduct.
    assert not (tmp_path / "lied.vsa.products-meta.json").exists()


def test_eigen_vsa_notes_en_translit(tmp_path) -> None:
    source = _bron(tmp_path)
    args = ["svg", str(source), "--engine", "eigen", "--view", "vsa-notes"]
    args += ["--translit-modus", "cyrl", "--allow-noncanonical"]
    assert main(args) == 0
    assert (tmp_path / "lied.vsa.eigen-vsa-notes.translit-cyrl.svg").exists()


def test_view_zonder_eigen_is_fout(tmp_path, capsys) -> None:
    source = _bron(tmp_path)
    assert main(["svg", str(source), "--view", "notes", "--allow-noncanonical"]) == 1
    assert "--engine eigen" in capsys.readouterr().err


def test_translit_alleen_met_eigen_is_fout(tmp_path, capsys) -> None:
    source = _bron(tmp_path)
    args = ["svg", str(source), "--engine", "eigen", "--translit-modus", "latn"]
    args += ["--translit-alleen", "--allow-noncanonical"]
    assert main(args) == 1
    assert "--translit-alleen" in capsys.readouterr().err


def test_standaard_blijft_vsa_notatie(tmp_path) -> None:
    source = _bron(tmp_path)
    assert main(["svg", str(source), "--allow-noncanonical"]) == 0
    assert (tmp_path / "lied.vsa.svg").exists()
    assert not (tmp_path / "lied.vsa.eigen-notes.svg").exists()


def test_bogen_zonder_eigen_is_fout(tmp_path, capsys) -> None:
    source = _bron(tmp_path)
    assert main(["svg", str(source), "--bogen", "auto", "--allow-noncanonical"]) == 1
    assert "--engine eigen" in capsys.readouterr().err


def test_stokken_en_systemen_zonder_eigen_is_fout(tmp_path, capsys) -> None:
    source = _bron(tmp_path)
    for extra in (["--stokken", "omhoog"], ["--systemen", "2"]):
        assert main(["svg", str(source), *extra, "--allow-noncanonical"]) == 1
        assert "--engine eigen" in capsys.readouterr().err


def test_systemen_via_cli(tmp_path) -> None:
    source = _bron(tmp_path)
    assert (
        main(
            [
                "svg",
                str(source),
                "--engine",
                "eigen",
                "--systemen",
                "1",
                "--allow-noncanonical",
            ]
        )
        == 0
    )
    svg = (tmp_path / "lied.vsa.eigen-notes.svg").read_text(encoding="utf-8")
    assert svg.count('<g class="system"') == 1


def test_elm_token_achtste_is_punt() -> None:
    from vsa.music import Duration
    from vsa.template_instance import MappedNote
    from vsa.vsa_mvsa import elm_token

    def noot(soort: str) -> MappedNote:
        return MappedNote(
            lyric="la",
            duration=Duration(note_type=soort, dots=0),
            s_pitch=None,
            template_event={},
        )

    assert elm_token(noot("eighth")) == "."
    assert elm_token(noot("16th")) == ".."
    assert elm_token(noot("quarter")) == ""
