"""``syllabify`` interactief: meteen bewaren, Tab herleest, Esc stopt."""

from __future__ import annotations

import io
from pathlib import Path

from vsa.syllabify_review import review_file
from vsa.syllable_dict_check import (
    CODE_UNKNOWN,
    DictionaryPromptResult,
    DictSyllableFinding,
)


def _finding(word: str, line: int) -> DictSyllableFinding:
    return DictSyllableFinding(CODE_UNKNOWN, word, None, line, 1, "onbekend", "")


def _find(text: str) -> list[DictSyllableFinding]:
    return [
        _finding(word, number)
        for number, word in enumerate(text.split(), start=1)
        if word.startswith("fout")
    ]


def _run(path: Path, monkeypatch, answer) -> tuple[bool, list[str]]:
    asked: list[str] = []

    def fake_prompt(findings, **_kwargs):
        asked.append(findings[0].surface)
        return answer(findings[0].surface)

    monkeypatch.setattr(
        "vsa.syllable_dict_check.prompt_dictionary_fixes", fake_prompt
    )
    aborted = review_file(
        path,
        refresh=lambda t: t,
        find=_find,
        apply=lambda t, pairs: t.replace(pairs[0][0], pairs[0][1]),
        stdin=io.StringIO(),
        stdout=io.StringIO(),
    )
    return aborted, asked


def test_choice_is_written_before_the_next_question(tmp_path, monkeypatch):
    path = tmp_path / "lied.mvsa"
    path.write_text("fout1\nfout2\n", encoding="utf-8")

    def answer(word):
        if word == "fout1":
            return DictionaryPromptResult(replacements=[("fout1", "goed1")])
        assert path.read_text(encoding="utf-8") == "goed1\nfout2\n"
        return DictionaryPromptResult(aborted=True)

    aborted, asked = _run(path, monkeypatch, answer)
    assert aborted
    assert asked == ["fout1", "fout2"]
    assert path.read_text(encoding="utf-8") == "goed1\nfout2\n"


def test_tab_after_own_edit_rechecks_the_file(tmp_path, monkeypatch):
    path = tmp_path / "lied.mvsa"
    path.write_text("fout1\nfout2\n", encoding="utf-8")

    def answer(word):
        if word == "fout1":
            path.write_text("fout3\nfout2\n", encoding="utf-8")
        return DictionaryPromptResult()  # Tab

    aborted, asked = _run(path, monkeypatch, answer)
    assert not aborted
    assert asked == ["fout1", "fout3", "fout2"]
    assert path.read_text(encoding="utf-8") == "fout3\nfout2\n"


def test_tab_without_edit_skips_once(tmp_path, monkeypatch):
    path = tmp_path / "lied.mvsa"
    path.write_text("fout1\nfout2\n", encoding="utf-8")

    aborted, asked = _run(path, monkeypatch, lambda _w: DictionaryPromptResult())
    assert not aborted
    assert asked == ["fout1", "fout2"]


def test_split_word_after_melisma_is_offered_and_joined(tmp_path, monkeypatch):
    from vsa import syllable_dict_check as check
    from vsa.syllabify_review import find_split_words

    monkeypatch.setattr(
        check,
        "canonical_syllable_form",
        lambda word: word if word.replace("-", "") in {"nedergedaald", "over"} else None,
    )
    path = tmp_path / "lied.mvsa"
    path.write_text(
        "L: Hij ne~&~ der-ge-daald,_ | die o~&~ (ver ons) Hem~&~  te-gen\n",
        encoding="utf-8",
    )

    aborted = review_file(
        path,
        refresh=lambda t: t,
        find=lambda _t: [],
        apply=lambda t, _p: t,
        joins=find_split_words,
        stdin=io.StringIO("\n\n"),
        stdout=io.StringIO(),
    )

    assert not aborted
    assert path.read_text(encoding="utf-8") == (
        "L: Hij ne~&~ -der-ge-daald,_ | die o~&~ (-ver ons) Hem~&~  te-gen\n"
    )


def test_import_keeps_melisma_out_of_recitative(tmp_path):
    from vsa.mvsa_import import import_score_to_mvsa

    def note(step: str, text: str | None) -> str:
        lyric = f"<lyric><syllabic>single</syllabic><text>{text}</text></lyric>"
        return (
            f"<note><pitch><step>{step}</step><octave>4</octave></pitch>"
            f"<duration>1</duration><type>quarter</type>{lyric if text else ''}</note>"
        )

    notes = note("A", "uit") + note("A", "de") + note("A", "Hij")
    notes += note("A", "ne") + note("B", None) + note("C", "der")
    xml = (
        '<score-partwise><part-list><score-part id="P1"><part-name>S</part-name>'
        '</score-part></part-list><part id="P1"><measure number="1">'
        f"<attributes><divisions>1</divisions></attributes>{notes}"
        "</measure></part></score-partwise>"
    )

    path = tmp_path / "lied.musicxml"
    path.write_text(xml, encoding="utf-8")
    text = import_score_to_mvsa(path)

    assert "ne~&~" in text
    assert "()" not in text
