"""``vsa taal``: taal afleiden, invullen en controleren."""

from __future__ import annotations

from pathlib import Path

from vsa.cli import main
from vsa.taal import analyseer_taal, voeg_taal_toe, verwerk_taal

MVSA = """---
titel: Proef
soort: tropaar
---

@do F4
@mode major

L: {lyric} |
S: a4 - |
A: f4 - |
T: c4 - |
B: f3 - |
"""


def test_taal_volgt_uit_schrift_en_aanduiding() -> None:
    assert analyseer_taal(MVSA.format(lyric="Heer_ U_"), ".mvsa").talen == ("nl",)
    assert analyseer_taal(MVSA.format(lyric="Свя_ тый_"), ".mvsa").talen == ("ksl",)
    assert analyseer_taal(MVSA.format(lyric="Свя_ Heer_"), ".mvsa").talen == (
        "nl",
        "ksl",
    )
    ro = "@taal ro\n" + MVSA.format(lyric="Doam_ ne_").split("---\n\n")[1]
    assert analyseer_taal(ro, ".mvsa").talen == ("ro",)
    assert analyseer_taal("@taal ro\nDoamne\n", ".vsa").talen == ("ro",)


def test_invullen_na_titel_en_idempotent(tmp_path: Path) -> None:
    path = tmp_path / "lied.mvsa"
    path.write_bytes(MVSA.format(lyric="Heer_ U_").replace("\n", "\r\n").encode())
    assert verwerk_taal(path, check=True).status == "ontbreekt"
    assert verwerk_taal(path).status == "ingevuld"
    data = path.read_bytes()
    assert b"titel: Proef\r\ntaal: nl\r\nsoort: tropaar\r\n" in data
    assert b"\n" not in data.replace(b"\r\n", b"")
    assert verwerk_taal(path).status == "ok"
    assert path.read_bytes() == data


def test_zonder_frontmatter_en_zonder_tekst() -> None:
    assert voeg_taal_toe("Господи\n", ".vsa").startswith("---\ntaal: ksl\n---\n")
    assert voeg_taal_toe("", ".vsa") == ""


def test_tegenspraak_is_een_fout(tmp_path: Path) -> None:
    path = tmp_path / "lied.vsa"
    path.write_text("---\ntaal: nl\n---\n@taal nl\nГосподи\n", encoding="utf-8")
    assert verwerk_taal(path).status == "fout"


def test_cli_slaat_input_over(tmp_path: Path, capsys) -> None:
    (tmp_path / "input").mkdir()
    vreemd = tmp_path / "input" / "a.vsa"
    vreemd.write_text("Heer\n", encoding="utf-8")
    eigen = tmp_path / "b.vsa"
    eigen.write_text("Heer\n", encoding="utf-8")
    assert main(["taal", str(tmp_path), "--check"]) == 1
    assert main(["taal", str(tmp_path), "--dry-run"]) == 0
    assert eigen.read_text(encoding="utf-8") == "Heer\n"
    assert main(["taal", str(tmp_path)]) == 0
    assert main(["taal", str(tmp_path), "--check"]) == 0
    assert vreemd.read_text(encoding="utf-8") == "Heer\n"
    capsys.readouterr()
