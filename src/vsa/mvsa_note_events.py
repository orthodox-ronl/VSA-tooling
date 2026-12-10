"""Noot- en lettergreepmodel voor de MVSA-export (migratieplan stap 9).

Gedeeld door ``mvsa_musicxml``, ``mvsa_melisma`` en ``mvsa_recite``.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .music import Duration, Pitch


@dataclass
class LyricSyllable:
    text: str
    syllabic: str = "single"
    number: int = 1
    extend: bool = False  # MusicXML <extend/> (melisma-lijn na lettergreep)


@dataclass
class NoteEvent:
    pitch: Pitch | None  # None = stemrust (``r`` / ``R``)
    duration: Duration
    lyrics: list[LyricSyllable] = field(default_factory=list)
    recite: bool = False
    spacer: bool = False  # onzichtbare kop, zichtbare lyric (partituur-recite)
    duration_divisions: int | None = None  # override MusicXML <duration>
    stemless: bool = False  # stokloos (||O||-midden of spacer)
    breve_head: bool = False  # print als ||O||; metrisch = duration (niet type=breve)
    slur_start: bool = False  # melisma-boog start (S2) — alleen bij toonwissels
    slur_stop: bool = False  # melisma-boog eind
    # Stemslot ``=``: zelfde toon opnieuw aanslaan; nooit samenvoegen/tie.
    restrike: bool = False
    # Triool ``3{…}``: aantal in de groep (3) en begin/eind van de groep.
    tuplet: int | None = None
    tuplet_start: bool = False
    tuplet_stop: bool = False
    tie_start: bool = False  # same-pitch hold-keten (I2)
    tie_stop: bool = False
    caesura: bool = False  # L-mark [//] → <caesura/>
    # Optionele ELM-duur voor Coria-rust (None = standaard ``~`` / kwart).
    caesura_elm: str | None = None
    breath: bool = False  # L-mark [adem] → <breath-mark/>
    fermata: bool = False  # L-mark [ferm] → <fermata/>
    dynamics: str | None = None  # L-mark [mf] e.d. → <dynamics><mf/>
    wedge_start: str | None = None  # crescendo | diminuendo
    wedge_stop: bool = False
    direction_words: str | None = None  # L-mark [rit]/[atempo] → <words>
    # L-sprongtekens → maat-nav (alleen partituur; ids als speelplan ``_emit_nav_marks``).
    nav_marks: list[str] = field(default_factory=list)


def _pitch_equal(a: Pitch | None, b: Pitch | None) -> bool:
    if a is None or b is None:
        return a is None and b is None
    return a.step == b.step and a.octave == b.octave and a.alter == b.alter

# L-uitvoeraanwijzingen op ``NoteEvent``: ``attach=before`` hoort bij de eerste
# noot, ``attach=after`` bij de laatste noot van wat wordt samengevoegd.
_MARKS_BEFORE = ("dynamics", "wedge_start", "direction_words")

_MARKS_AFTER = ("caesura", "caesura_elm", "breath", "fermata", "wedge_stop")


def _carry_marks(run: list[NoteEvent], out: list[NoteEvent]) -> list[NoteEvent]:
    """Behoud de uitvoeraanwijzingen van *run* op de samengevoegde noten *out*."""
    for name in _MARKS_BEFORE:
        for note in run:
            if getattr(note, name):
                setattr(out[0], name, getattr(note, name))
                break
    for name in _MARKS_AFTER:
        for note in reversed(run):
            if getattr(note, name):
                setattr(out[-1], name, getattr(note, name))
                break
    for note in run:
        for mark in note.nav_marks:
            if mark not in out[0].nav_marks:
                out[0].nav_marks.append(mark)
    return out
