"""Same-pitch melisma: samentrekken, tie-ketens en slurs (S2/S13, M5a).

Verplaatst uit ``mvsa_musicxml`` (migratieplan stap 9, slice 3).
"""

from __future__ import annotations

from dataclasses import replace

from .music import Duration
from .mvsa_note_events import LyricSyllable, NoteEvent, _carry_marks, _pitch_equal


def _note_divs(ev: NoteEvent) -> int:
    if ev.duration_divisions is not None:
        return ev.duration_divisions
    return ev.duration.divisions_value

_DIVS_TO_DURATION: dict[int, Duration] = {
    1: Duration(note_type="16th", dots=0),
    2: Duration(note_type="eighth", dots=0),
    3: Duration(note_type="eighth", dots=1),
    4: Duration(note_type="quarter", dots=0),
    6: Duration(note_type="quarter", dots=1),
    7: Duration(note_type="quarter", dots=2),  # double-dotted quarter
    8: Duration(note_type="half", dots=0),
    12: Duration(note_type="half", dots=1),
    14: Duration(note_type="half", dots=2),  # double-dotted half
    16: Duration(note_type="whole", dots=0),
    24: Duration(note_type="whole", dots=1),
    28: Duration(note_type="whole", dots=2),  # _.&-&_. same-pitch (7 quarters)
    # Geen 32→breve: MuseScore zet durationType=breve en rekt de maat (corrupt).
}

# Melisma-collapse partituur/MSCZ: alleen ongestipt (MuseScore dropte dots
# bij senza-misura-import → stem-len mismatch → “corrupt score”).
_COLLAPSE_SAFE_DIVS = frozenset({1, 2, 4, 8, 16})

_PACK_ORDER = (16, 8, 4, 2, 1)

# Playback/Coria: gestipte standaardduuren ok (geen MuseScore-import).
_PACK_ORDER_DOTTED = (28, 24, 16, 14, 12, 8, 7, 6, 4, 3, 2, 1)


def _duration_from_divs(divs: int) -> tuple[Duration, int | None]:
    """Map divisions → (Duration, optional duration_divisions override).

    Nooit MusicXML ``type=breve``: MuseScore gebruikt dat als maatbreedte
    (vaak 8/4) en stemmen lopen uit sync. Wel tot dubbelgepunt whole (28).
    """
    if divs in _DIVS_TO_DURATION:
        return _DIVS_TO_DURATION[divs], None
    for note_type, base in (
        ("whole", 16),
        ("half", 8),
        ("quarter", 4),
        ("eighth", 2),
        ("16th", 1),
    ):
        if divs == base:
            return Duration(note_type=note_type, dots=0), None
        if divs == base + base // 2:
            return Duration(note_type=note_type, dots=1), None
        if base >= 4 and divs == base + base // 2 + base // 4:
            return Duration(note_type=note_type, dots=2), None
    return Duration(note_type="quarter", dots=0), divs


def _pack_safe_divs(total: int, *, allow_dotted: bool = False) -> list[int]:
    """Split ``total`` into standaardduuren ≤ dotted-whole.

    Partituur (``allow_dotted=False``): alleen ongestipt ≤ whole (I1+I2).
    Playback: gestipte waarden toegestaan.
    """
    if total <= 0:
        return []
    parts: list[int] = []
    remaining = total
    order = _PACK_ORDER_DOTTED if allow_dotted else _PACK_ORDER
    for size in order:
        while remaining >= size:
            parts.append(size)
            remaining -= size
    return parts


def _pack_along_slots(slot_divs: list[int]) -> list[int]:
    """Same-pitch-run die niet in één duur past: splits op de slotgrenzen.

    Regel 1 (volgorde): de stukken volgen de ``.mvsa``-slots (het ritme van
    L/S), niet «grootste waarde eerst». Elk stuk is een aaneengesloten reeks
    slots met als som één ongestipte standaardduur (≤ whole); gekozen wordt
    de indeling met de **minste** stukken (bij gelijkspel: grootste eerst).
    Een slot dat zelf geen veilige duur
    is en nergens in past, wordt alleen binnen dat slot opgesplitst.
    """
    n = len(slot_divs)
    best: list[list[int] | None] = [None] * (n + 1)
    best[n] = []
    for i in range(n - 1, -1, -1):
        cand: list[int] | None = None
        total = 0
        for j in range(i, n):
            total += slot_divs[j]
            rest = best[j + 1]
            if total in _COLLAPSE_SAFE_DIVS and rest is not None:
                option = [total, *rest]
                # Gelijk aantal: grotere waarden eerst (oude volgorde, zolang
                # die op slotgrenzen valt).
                if cand is None or (len(option), [-d for d in option]) < (
                    len(cand),
                    [-d for d in cand],
                ):
                    cand = option
        if cand is None:
            rest = best[i + 1]
            assert rest is not None
            cand = [*_pack_safe_divs(slot_divs[i], allow_dotted=False), *rest]
        best[i] = cand
    result = best[0]
    assert result is not None
    return result


def _pack_same_pitch_run(
    run: list[NoteEvent], *, allow_dotted: bool = False
) -> list[NoteEvent]:
    """One same-pitch melisma run → one note or a tie-chain (I2)."""
    # S8 recite-print: breve + spacers niet samentrekken (zelfde pitch).
    # Korte recite (n < 6, nog geen ||O||): ook niet — één noot per lettergreep.
    if any(n.spacer or n.breve_head or n.recite for n in run):
        return list(run)
    # Eén noot in deze pitch-run: niet herbouwen (behoud extend/slur van
    # multi-pitch-melisma). Alleen langere same-pitch-runs packen/collapsen.
    if len(run) == 1:
        return list(run)
    first = run[0]
    total = sum(_note_divs(n) for n in run)

    if allow_dotted:
        # Coria stript ``<tie>``: prefer one sounding note when representable.
        dur, div_override = _duration_from_divs(total)
        if div_override is None:
            # ≤ double-dotted whole: één MusicXML-duur, type en duration matchen.
            # Collapse: geen melisma-extender op de ene klinkende noot.
            lyrics = [
                LyricSyllable(
                    text=ly.text,
                    syllabic=ly.syllabic,
                    number=ly.number,
                    extend=False,
                )
                for ly in first.lyrics
            ]
            single = NoteEvent(
                pitch=first.pitch,
                duration=dur,
                lyrics=lyrics,
                recite=first.recite,
                spacer=first.spacer,
                breve_head=first.breve_head,
                duration_divisions=None,
                stemless=first.stemless,
                restrike=first.restrike,
            )
            return _carry_marks(run, [single])
        # Langer dan één standaardduur (bijv. 8 kwarten = 32): nooit
        # ``type=quarter`` + ``duration=32`` — MuseScore heraanslaat elke
        # kwart. Fall through naar I2-tie-keten (ongestipt ≤ whole).
        # Coria kan bij tie-joins heraanslaan; beter dan per-kwart chops.

    if total in _COLLAPSE_SAFE_DIVS:
        parts = [total]
    else:
        parts = _pack_along_slots([_note_divs(n) for n in run])
    if not parts:
        lyrics = [
            LyricSyllable(
                text=ly.text,
                syllabic=ly.syllabic,
                number=ly.number,
                extend=False,
            )
            for ly in first.lyrics
        ]
        single = NoteEvent(
            pitch=first.pitch,
            duration=first.duration,
            lyrics=lyrics,
            recite=first.recite,
            spacer=first.spacer,
            breve_head=first.breve_head,
            duration_divisions=first.duration_divisions,
            stemless=first.stemless,
            restrike=first.restrike,
        )
        return _carry_marks(run, [single])
    out: list[NoteEvent] = []
    for i, divs in enumerate(parts):
        dur, div_override = _duration_from_divs(divs)
        if i == 0:
            lyrics = [
                LyricSyllable(
                    text=ly.text,
                    syllabic=ly.syllabic,
                    number=ly.number,
                    # Collapse/tie-keten: extender alleen bij multi-pitch elders.
                    extend=False,
                )
                for ly in first.lyrics
            ]
        else:
            lyrics = []
        out.append(
            NoteEvent(
                pitch=first.pitch,
                duration=dur,
                lyrics=lyrics,
                recite=first.recite,
                spacer=first.spacer,
                breve_head=first.breve_head if i == 0 else False,
                duration_divisions=div_override,
                stemless=first.stemless,
                restrike=first.restrike,
                tie_start=(i < len(parts) - 1),
                tie_stop=(i > 0),
            )
        )
    return _carry_marks(run, out)


def _finalize_same_pitch_run(packed: list[NoteEvent]) -> list[NoteEvent]:
    """Lyric/slur-opschoning binnen één same-pitch-run (niet over S8-spacers)."""
    # S8 / korte recite: per-lettergreep-lyrics behouden; geen frase-slur.
    if any(n.spacer or n.breve_head or n.recite for n in packed):
        return list(packed)

    n = len(packed)
    if n == 1:
        only = packed[0]
        # Enkele noot in deze pitch-run: behoud extend/slur van multi-pitch-
        # melisma (gezet in ``_position_to_notes``). Same-pitch-collapse heeft
        # extend al uitgezet in ``_pack_same_pitch_run``.
        # Soft hyphen (L3/K4): ``begin`` zonder extend blijft ``begin`` —
        # dat opent het streepje naar de volgende lettergreep; niet naar
        # ``single`` terugzetten.
        lyrics = [
            LyricSyllable(
                text=ly.text,
                syllabic=ly.syllabic,
                number=ly.number,
                extend=ly.extend,
            )
            for ly in only.lyrics
        ]
        return [replace(only, lyrics=lyrics)]

    use_slur = any(
        packed[i].pitch is not None
        and packed[i + 1].pitch is not None
        and not _pitch_equal(packed[i].pitch, packed[i + 1].pitch)
        for i in range(n - 1)
    )
    n_sounding = sum(1 for note in packed if note.pitch is not None)
    out: list[NoteEvent] = []
    for i, note in enumerate(packed):
        lyrics = list(note.lyrics)
        if i == 0 and lyrics:
            lyrics = [
                LyricSyllable(
                    text=ly.text,
                    # Soft hyphen (L3/K4) en melisma-syllabic uit
                    # ``_position_to_notes`` behouden; niet herschrijven.
                    # Extend wel: klinkende vervolgnoten in deze run.
                    syllabic=ly.syllabic,
                    number=ly.number,
                    # Geen extender over rustslots.
                    extend=n_sounding > 1,
                )
                for ly in lyrics
            ]
        elif i > 0:
            lyrics = []
        out.append(
            replace(
                note,
                lyrics=lyrics,
                slur_start=(use_slur and i == 0),
                slur_stop=(use_slur and i == n - 1),
            )
        )
    return out


def _note_has_lyric_text(note: NoteEvent) -> bool:
    """True als de noot gezongen lettergreeptekst draagt (K2/K3)."""
    return any((ly.text or "").strip() for ly in note.lyrics)


def _collapse_same_pitch_melisma(
    notes: list[NoteEvent], *, allow_dotted: bool = False
) -> list[NoteEvent]:
    """Same-pitch melisma → collapse and/or tie-keten (S13/R7 / M5a).

    *allow_dotted* (playback/Coria): behoud gestipte ELM's; same-pitch → één
    noot zolang de som ≤ dubbelgepunt whole (28). Langer → I2-tie-keten
    (geen ``type``/``duration``-mismatch; MuseScore heraanslaat anders).
    Partituur/MSCZ (default): **I1** ongestipt ≤ whole; **I2** tie-keten.

    Collapse alleen **binnen één lettergreep** (K2/L3/M5a): een noot met
    eigen lyric-tekst is een nieuwe lettergreep en mag niet met de vorige
    same-pitch-noot worden samengevoegd (hyphen ≠ melisma).

    Slur alleen bij toonwissels binnen die lettergreep (S2/S13); pure hold
    → ties (partituur, of playback bij overflow) of één noot (playback ≤ 28).
    """
    if not notes:
        return notes
    if len(notes) == 1:
        return _apply_melisma_slurs_by_syllable(notes)

    runs: list[list[NoteEvent]] = []
    for note in notes:
        # Vervolgslot zonder eigen tekst mag same-pitch bij de vorige;
        # nieuwe lettergreep (lyric) breekt de run — ook bij gelijke toon.
        # ``=`` (restrike): zelfde toon opnieuw aanslaan → eigen run.
        if (
            runs
            and _pitch_equal(runs[-1][-1].pitch, note.pitch)
            and not _note_has_lyric_text(note)
            and not note.restrike
            # Triool-noten nooit samenvoegen (duur is 2/3 van de geschreven waarde).
            and not note.tuplet
            and not runs[-1][-1].tuplet
        ):
            runs[-1].append(note)
        else:
            runs.append([note])

    out: list[NoteEvent] = []
    for run in runs:
        packed = _pack_same_pitch_run(run, allow_dotted=allow_dotted)
        out.extend(_finalize_same_pitch_run(packed))
    return _apply_melisma_slurs_by_syllable(out)


def _apply_melisma_slurs_by_syllable(notes: list[NoteEvent]) -> list[NoteEvent]:
    """S2/S13: melisma-slur per lettergreep bij toonwissels; nooit open slur.

    Groep = noot met lyric-tekst + lyric-loze vervolgnoten tot de volgende
    lettergreep. Recite/spacers: geen slur (R4).
    """
    if not notes:
        return notes

    groups: list[list[int]] = []
    for i, note in enumerate(notes):
        if not groups or _note_has_lyric_text(note):
            groups.append([i])
        else:
            groups[-1].append(i)

    slur_start = [False] * len(notes)
    slur_stop = [False] * len(notes)
    force_extend = [False] * len(notes)

    for group in groups:
        group_notes = [notes[i] for i in group]
        if any(n.spacer or n.breve_head or n.recite for n in group_notes):
            continue
        sounding = [i for i in group if notes[i].pitch is not None]
        if len(sounding) < 2:
            continue
        # Slur + extender bij toonwissels, of bij ``=`` (zelfde toon opnieuw
        # aangeslagen binnen de lettergreep: ook een melisma).
        if not any(
            not _pitch_equal(notes[sounding[j]].pitch, notes[sounding[j + 1]].pitch)
            for j in range(len(sounding) - 1)
        ) and not any(notes[i].restrike for i in sounding[1:]):
            continue
        slur_start[sounding[0]] = True
        slur_stop[sounding[-1]] = True
        force_extend[sounding[0]] = True

    out: list[NoteEvent] = []
    for i, note in enumerate(notes):
        lyrics = list(note.lyrics)
        if force_extend[i] and lyrics:
            lyrics = [
                LyricSyllable(
                    text=ly.text,
                    # ``single`` blijft ``single`` (K3/K4): extend alleen.
                    syllabic=ly.syllabic,
                    number=ly.number,
                    extend=True,
                )
                for ly in lyrics
            ]
        out.append(
            replace(
                note,
                lyrics=lyrics,
                slur_start=slur_start[i],
                slur_stop=slur_stop[i],
            )
        )
    return out
