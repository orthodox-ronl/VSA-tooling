"""``vsa syllabify`` op Markdown met ``::: vsa``-blokken."""

from __future__ import annotations

import pytest

from vsa.cli import main
from vsa.markdown_syllabify import apply_replacements_to_block

PAGINA = """---
title: Heilige dag
---

## Heilige kop

{{< kop >}}Heilige vader{{< /kop >}}

::: vsa uitlijning=links
do: F4
Heilige vader, {Hei_}lige God *
:::

Heilige tekst buiten het blok.
"""


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
def test_alleen_blok_verandert(tmp_path, capsys, newline):
    pad = tmp_path / "index.md"
    pad.write_bytes(PAGINA.replace("\n", newline).encode("utf-8"))

    main(["syllabify", str(pad)])

    na = pad.read_bytes().decode("utf-8")
    oud = PAGINA.replace("\n", newline).split(newline)
    nieuw = na.split(newline)
    assert len(nieuw) == len(oud)
    anders = [i for i, (a, b) in enumerate(zip(oud, nieuw)) if a != b]
    assert anders == [10]
    assert nieuw[10].startswith("Hei-li-ge va-der")
    assert "syllabify: 1 blok(ken), 1 regel(s) gewijzigd" in capsys.readouterr().out


def test_dry_run_schrijft_niet(tmp_path, capsys):
    pad = tmp_path / "index.md"
    pad.write_text(PAGINA, encoding="utf-8")

    assert main(["syllabify", str(pad), "--dry-run"]) == 0

    assert pad.read_text(encoding="utf-8") == PAGINA
    assert "regel 11: Hei-li-ge" in capsys.readouterr().out


def test_fout_in_blok_wordt_gemeld_met_regel(tmp_path, capsys):
    pad = tmp_path / "index.md"
    pad.write_text("Tekst\n\n::: vsa\n{Hei_ God *\n:::\n", encoding="utf-8")

    assert main(["syllabify", str(pad)]) == 1

    uit = capsys.readouterr()
    assert "3" in uit.out + uit.err
    assert "Traceback" not in uit.err


def test_niet_afgesloten_blok(tmp_path, capsys):
    pad = tmp_path / "index.md"
    bron = "::: vsa\nHeilige God *\n"
    pad.write_text(bron, encoding="utf-8")

    assert main(["syllabify", str(pad)]) == 1

    assert pad.read_text(encoding="utf-8") == bron
    assert "niet afgesloten" in capsys.readouterr().err


def test_correctie_alleen_in_eigen_blok(tmp_path):
    pad = tmp_path / "index.md"
    pad.write_text(
        "profeet\n\n::: vsa\nprofeet *\n:::\n\n::: vsa\nprofeet *\n:::\n",
        encoding="utf-8",
    )

    assert apply_replacements_to_block(pad, 7, [("profeet", "pro-feet")])

    assert pad.read_text(encoding="utf-8").split("\n") == [
        "profeet", "", "::: vsa", "profeet *", ":::", "",
        "::: vsa", "pro-feet *", ":::", "",
    ]


@pytest.mark.parametrize("commando", ["validate", "syllabify"])
def test_antwoord_op_vraag_komt_in_markdown(tmp_path, monkeypatch, commando):
    """Wat de gebruiker op een TTY kiest, staat daarna in het bestand."""
    from vsa import syllable_dict_check as check

    def antwoord(findings, **_kwargs):
        return check.DictionaryPromptResult(
            replacements=[("Zefanjaxq", "Ze-fan-jaxq")]
        )

    monkeypatch.setattr(check, "is_interactive_stdin", lambda stdin=None: True)
    monkeypatch.setattr(check, "prompt_dictionary_fixes", antwoord)
    pad = tmp_path / "index.md"
    pad.write_text("Zefanjaxq\n\n::: vsa\nZefanjaxq *\n:::\n", encoding="utf-8")

    main([commando, str(pad)])

    assert pad.read_text(encoding="utf-8") == (
        "Zefanjaxq\n\n::: vsa\nZe-fan-jaxq *\n:::\n"
    )
