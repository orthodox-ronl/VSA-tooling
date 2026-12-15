"""Recite-printmodel voor de partituur: 1-(n-2)-1 (S8, M10).

Verplaatst uit ``mvsa_musicxml`` (migratieplan stap 9, slice 3).
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

from .music import Duration
from .mvsa_note_events import NoteEvent, _carry_marks, _pitch_equal

# Partituur-print: recite met ≥6 lettergrepen → 1-(n-2)-1 (randnoten + ||O||).
# Midden: stokloos met breve-kop; metrisch = randduur (geen MusicXML type=breve —
# MuseScore rekt die anders tot 8/4 en blaas maten op).
RECITE_PRINT_COLLAPSE_MIN = 6

# Uitzondering op S8 voor de oefenspeler: die speelt en toont één noot per
# lettergreep (geen breve + spacers). Alleen binnen ``recite_per_lettergreep()``.
_RECITE_SAMENVOUWEN: ContextVar[bool] = ContextVar("recite_samenvouwen", default=True)


@contextmanager
def recite_per_lettergreep(aan: bool = True) -> Iterator[None]:
    """Binnen dit blok krijgt recite in de partituur één noot per lettergreep (geen S8)."""
    token = _RECITE_SAMENVOUWEN.set(not aan)
    try:
        yield
    finally:
        _RECITE_SAMENVOUWEN.reset(token)


def _collapse_recite_for_partituur(
    notes: list[NoteEvent],
    *,
    edge_dur: Duration,
) -> list[NoteEvent]:
    """Printmodel 1-(n-2)-1 met spacers (model A) voor ``n ≥ RECITE_PRINT_COLLAPSE_MIN``.

    Eerste en laatste lettergreep: zichtbare randnoot (``edge_dur``).
    Midden: één stokloze breve (``||O||``) met de **eerste** midden-lettergreep
    gecentreerd; overige midden-lettergrepen elk op een spacer-noot (onzichtbare
    kop, **zichtbare** lyric — geen ``print-object=no`` op de hele noot).
    Elke slot duurt ``edge_dur``, zodat de speelduur = ``n ×`` rand = Coria.
    Geen melisma-extender onder de recite-body.
    """
    n = len(notes)
    if n < RECITE_PRINT_COLLAPSE_MIN or not _RECITE_SAMENVOUWEN.get():
        return notes
    first = notes[0]
    last = notes[-1]
    middle = notes[1:-1]
    # Midden: stokloos + breve-kop in MSCZ; metrisch = edge (geen type=breve).
    out: list[NoteEvent] = [
        NoteEvent(
            pitch=first.pitch,
            duration=edge_dur,
            lyrics=list(first.lyrics),
            recite=True,
        ),
        NoteEvent(
            pitch=middle[0].pitch,
            duration=edge_dur,
            lyrics=list(middle[0].lyrics),
            recite=True,
            stemless=True,
            breve_head=True,
        ),
    ]
    for body in middle[1:]:
        out.append(
            NoteEvent(
                pitch=body.pitch,
                duration=edge_dur,
                lyrics=list(body.lyrics),
                recite=True,
                spacer=True,
                stemless=True,
            )
        )
    out.append(
        NoteEvent(
            pitch=last.pitch,
            duration=edge_dur,
            lyrics=list(last.lyrics),
            recite=True,
        )
    )
    for source, target in zip(notes, out):
        _carry_marks([source], [target])
    return out


def _duration_key(dur: Duration) -> tuple[str, int]:
    return (dur.note_type, dur.dots)


def _extend_recite_run_for_print(notes: list[NoteEvent], start: int) -> int:
    """Einde (exclusief) van recite-run vanaf *start*, incl. zelfde-toon-vervolg.

    Na een korte ``(…)``-recite mag een volgende lettergreep op dezelfde toon
    en duur (bijv. ``-le`` na ``(Al-le-lu-ja, Al)``) meetellen voor S8.
    """
    first = notes[start]
    end = start + 1
    while end < len(notes):
        nxt = notes[end]
        if nxt.spacer or nxt.breve_head:
            break
        if not _pitch_equal(first.pitch, nxt.pitch):
            break
        if _duration_key(nxt.duration) != _duration_key(first.duration):
            break
        if not nxt.recite and not nxt.lyrics:
            break
        end += 1
        if not nxt.recite:
            # Eén of meer vervolgnoten na de haakjes-recite; blijf zoeken.
            continue
    return end


def _measure_has_s8_eligible_run(notes: list[NoteEvent]) -> bool:
    """True als deze stem in de maat minstens één S8-collapse zou krijgen.

    Telt reeds ge-collapse'de breve/spacers mee, én verse recite-runs na
    zelfde-toon-vervolg (``_extend_recite_run_for_print``).
    """
    if not notes:
        return False
    i = 0
    while i < len(notes):
        cur = notes[i]
        if cur.spacer or cur.breve_head:
            return True
        if not cur.recite:
            i += 1
            continue
        end = _extend_recite_run_for_print(notes, i)
        if end - i >= RECITE_PRINT_COLLAPSE_MIN:
            return True
        i = end
    return False


def _apply_recite_print_collapse_gated(
    measure_by_voice: dict[str, list[NoteEvent]],
) -> dict[str, list[NoteEvent]]:
    """S8-breve alleen als **alle** klinkende stemmen S8-geschikt zijn.

    Contract S8 stemmen-sync: heeft één stem géén (lange) recite — bijv.
    toonwissels terwijl een andere stem doorhoudt en via zelfde-toon-vervolg
    wél ``n ≥ 6`` haalt — dan géén breve; elke stem houdt één noot per
    lettergreep (zelfde aantallen als de stemmen zonder collapse).
    """
    if not _RECITE_SAMENVOUWEN.get():
        return measure_by_voice
    sounding = {
        key: evs
        for key, evs in measure_by_voice.items()
        if any(ev.pitch is not None for ev in evs)
    }
    if sounding and not all(
        _measure_has_s8_eligible_run(evs) for evs in sounding.values()
    ):
        return measure_by_voice
    return {
        key: _apply_recite_print_collapse_to_measure(evs)
        for key, evs in measure_by_voice.items()
    }


def _apply_recite_print_collapse_to_measure(
    notes: list[NoteEvent],
) -> list[NoteEvent]:
    """S8 op maatniveau: korte recite + zelfde-toon-vervolg → 1-(n-2)-1.

    Reeds ge-collapse'de S8 (breve/spacers) blijft onaangeroerd. Alleen
    partituur-layout roept dit aan (via ``_apply_recite_print_collapse_gated``).
    """
    if not notes:
        return notes
    out: list[NoteEvent] = []
    i = 0
    while i < len(notes):
        cur = notes[i]
        if cur.spacer or cur.breve_head:
            out.append(cur)
            i += 1
            continue
        if not cur.recite:
            out.append(cur)
            i += 1
            continue
        end = _extend_recite_run_for_print(notes, i)
        run = notes[i:end]
        if len(run) >= RECITE_PRINT_COLLAPSE_MIN:
            out.extend(
                _collapse_recite_for_partituur(run, edge_dur=run[0].duration)
            )
        else:
            out.extend(run)
        i = end
    return out
