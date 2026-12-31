"""Convert MusicXML between Coria-playback (4 parts) and partituur (2 staves).

Used so ``mxl mscz`` / ``mscz mxl`` landen op de canonieke checklists.
Playback (vier parts) krijgt altijd piano-MIDI op elke stempartij (M8).
"""

from __future__ import annotations

import copy
from xml.etree import ElementTree as ET
from .musicxml_xml import local

_PLAYBACK_MIDI_SOUND = "keyboard.piano.grand"
_PLAYBACK_MIDI_PROGRAM = "1"
_PLAYBACK_MIDI_VOLUME = "78.7402"
_PLAYBACK_MIDI_PAN = "0"
_MIDI_CHILD_TAGS = frozenset({"score-instrument", "midi-device", "midi-instrument"})
_PLAYBACK_PART_NAMES = {
    "P1": ("Soprano", "S"),
    "P2": ("Alto", "A"),
    "P3": ("Tenor", "T"),
    "P4": ("Bass", "B"),
}
_PLAYBACK_CHANNELS = {"P1": 1, "P2": 2, "P3": 3, "P4": 4}


def ensure_partituur_musicxml(xml: str) -> str:
    """Return MusicXML with two empty-named SA/TB parts (twee voices per balk).

    Already-partituur scores (≤2 parts, empty names) are returned with names
    cleared. Four-part SATB is merged into SA + TB with voice 1 (stok omhoog)
    and voice 2 (stok omlaag).
    """
    root = ET.fromstring(xml)
    score_parts = _score_parts(root)
    if len(score_parts) <= 2:
        _clear_part_names(root)
        return _serialize(root)

    by_id = {pid: el for pid, el in _iter_parts(root)}
    if not {"P1", "P2", "P3", "P4"}.issubset(by_id):
        # Unknown multi-part layout: clear names and leave structure.
        _clear_part_names(root)
        return _serialize(root)

    title = _work_title(root)
    n_meas = max(len(list(by_id[p].findall("measure"))) for p in by_id)
    new_root = ET.Element("score-partwise", version=root.get("version") or "3.1")
    work = ET.SubElement(new_root, "work")
    ET.SubElement(work, "work-title").text = title
    part_list = ET.SubElement(new_root, "part-list")
    pg = ET.SubElement(part_list, "part-group", type="start", number="1")
    ET.SubElement(pg, "group-symbol").text = "bracket"
    for pid in ("P1", "P2"):
        sp = ET.SubElement(part_list, "score-part", id=pid)
        ET.SubElement(sp, "part-name")
        ET.SubElement(sp, "part-abbreviation")
    ET.SubElement(part_list, "part-group", type="stop", number="1")

    for pid, upper_id, lower_id, clef in (
        ("P1", "P1", "P2", ("G", "2")),
        ("P2", "P3", "P4", ("F", "4")),
    ):
        part_el = ET.SubElement(new_root, "part", id=pid)
        upper_meas = list(by_id[upper_id].findall("measure"))
        lower_meas = list(by_id[lower_id].findall("measure"))
        for mi in range(n_meas):
            um = upper_meas[mi] if mi < len(upper_meas) else None
            lm = lower_meas[mi] if mi < len(lower_meas) else None
            meas = ET.SubElement(part_el, "measure", number=str(mi + 1))
            if mi == 0:
                src_m = um if um is not None else lm
                attrs = ET.SubElement(meas, "attributes")
                ET.SubElement(attrs, "divisions").text = _divisions(src_m) or "4"
                key = ET.SubElement(attrs, "key")
                ET.SubElement(key, "fifths").text = _fifths(src_m) or "0"
                time = ET.SubElement(attrs, "time")
                ET.SubElement(time, "senza-misura")
                clef_el = ET.SubElement(attrs, "clef")
                ET.SubElement(clef_el, "sign").text = clef[0]
                ET.SubElement(clef_el, "line").text = clef[1]
            _merge_measure_notes(meas, um, lm, lyrics=(pid == "P1"))
            _copy_barlines(
                meas,
                um if um is not None else lm,
                is_last=(mi == n_meas - 1),
            )

    return _serialize(new_root)


def ensure_playback_musicxml(xml: str) -> str:
    """Return four-part Soprano/Alto/Tenor/Bass MusicXML for Coria.

    Two-staff partituur (chords or voice1+2) is exploded. MuseScore often
    exports SA/TB as **one** ``score-part`` with ``<staff>1``/``2`` (voices
    1/2 and 5/6); that is exploded the same way. Already-four-part SATB is
    returned with canonical part names.

    Elke playback-part is **monofoon**: één balk, ``staff``/``voice`` = 1,
    geen ``<chord/>``-leden (octaven/divisi-koppen → één toon; B2 later).
    """
    root = ET.fromstring(xml)
    score_parts = _score_parts(root)
    by_id = {pid: el for pid, el in _iter_parts(root)}

    if len(score_parts) >= 4 and {"P1", "P2", "P3", "P4"}.issubset(by_id):
        _normalize_playback_part_list(root)
    elif len(score_parts) == 2 and {"P1", "P2"}.issubset(by_id):
        root = _explode_partituur_to_playback(root, by_id)
    elif len(score_parts) == 1:
        only = next(iter(by_id.values()))
        if _part_uses_two_staves(only):
            synthetic = _virtual_sa_tb_parts_from_one_part(only)
            root = _explode_partituur_to_playback(root, synthetic)
        else:
            _normalize_playback_part_list(root)
    else:
        # Fallback: rename whatever we have; keep structure.
        _normalize_playback_part_list(root)

    _ensure_monophonic_parts(root)
    return _serialize(root)


def _part_uses_two_staves(part: ET.Element) -> bool:
    staves: set[str] = set()
    for note in part.iter():
        if local(note.tag) != "note":
            continue
        staff = _staff_of(note)
        if staff is not None:
            staves.add(staff)
    return "1" in staves and "2" in staves


def _staff_of(note: ET.Element) -> str | None:
    for child in note:
        if local(child.tag) == "staff" and (child.text or "").strip():
            return (child.text or "").strip()
    return None


def _direction_staff(direction: ET.Element) -> str | None:
    for child in direction:
        if local(child.tag) == "staff" and (child.text or "").strip():
            return (child.text or "").strip()
    return None


def _virtual_sa_tb_parts_from_one_part(part: ET.Element) -> dict[str, ET.Element]:
    """Split MuseScore 1-part / 2-staff into virtual P1 (SA) + P2 (TB)."""
    p1 = ET.Element("part", id="P1")
    p2 = ET.Element("part", id="P2")
    for meas in (el for el in part if local(el.tag) == "measure"):
        m1, m2 = _split_measure_by_staff(meas)
        p1.append(m1)
        p2.append(m2)
    return {"P1": p1, "P2": p2}


def _split_measure_by_staff(meas: ET.Element) -> tuple[ET.Element, ET.Element]:
    """Partition one measure's events into staff-1 and staff-2 streams."""
    m1 = ET.Element("measure", attrib=dict(meas.attrib))
    m2 = ET.Element("measure", attrib=dict(meas.attrib))
    current_staff = "1"
    for child in meas:
        tag = local(child.tag)
        if tag == "note":
            current_staff = _staff_of(child) or current_staff
            target = m1 if current_staff == "1" else m2
            target.append(copy.deepcopy(child))
        elif tag == "backup":
            target = m1 if current_staff == "1" else m2
            target.append(copy.deepcopy(child))
        elif tag == "direction":
            staff = _direction_staff(child)
            if staff == "2":
                m2.append(copy.deepcopy(child))
            else:
                m1.append(copy.deepcopy(child))
        elif tag in {"attributes", "barline"}:
            m1.append(copy.deepcopy(child))
            m2.append(copy.deepcopy(child))
        elif tag in {"print", "sound"}:
            m1.append(copy.deepcopy(child))
        else:
            m1.append(copy.deepcopy(child))
    return m1, m2


def _explode_partituur_to_playback(
    root: ET.Element, by_id: dict[str, ET.Element]
) -> ET.Element:
    title = _work_title(root)
    p1_meas = [el for el in by_id["P1"] if local(el.tag) == "measure"]
    p2_meas = [el for el in by_id["P2"] if local(el.tag) == "measure"]
    n_meas = max(len(p1_meas), len(p2_meas), 1)
    upper_lines = _staff_lines(p1_meas)
    lower_lines = _staff_lines(p2_meas)
    divisi = max(len(upper_lines), len(lower_lines)) > 2
    if divisi:
        names = _line_names(_UPPER_NAMES, len(upper_lines))
        names += _line_names(_LOWER_NAMES, len(lower_lines))
    else:
        names = ["S", "A", "T", "B"]
    part_ids = {name: f"P{i}" for i, name in enumerate(names, start=1)}
    new_root = ET.Element("score-partwise", version=root.get("version") or "3.1")
    work = ET.SubElement(new_root, "work")
    ET.SubElement(work, "work-title").text = title
    part_list = ET.SubElement(new_root, "part-list")
    long_names = {"S": "Soprano", "A": "Alto", "T": "Tenor", "B": "Bass"}
    for name, pid in part_ids.items():
        sp = ET.SubElement(part_list, "score-part", id=pid)
        ET.SubElement(sp, "part-name").text = long_names.get(name, name)
        ET.SubElement(sp, "part-abbreviation").text = name
        _set_piano_midi(sp, pid)

    voice_streams: dict[str, list[list[ET.Element]]] = {name: [] for name in names}
    for mi in range(n_meas):
        um = p1_meas[mi] if mi < len(p1_meas) else None
        lm = p2_meas[mi] if mi < len(p2_meas) else None
        if divisi:
            split = _lines_in_measure(um, upper_lines) + _lines_in_measure(
                lm, lower_lines
            )
        else:
            split = [*_split_staff_measure(um), *_split_staff_measure(lm)]
        for name, notes in zip(names, split):
            voice_streams[name].append(notes)

    for voice, pid in part_ids.items():
        part_el = ET.SubElement(new_root, "part", id=pid)
        for mi in range(n_meas):
            meas = ET.SubElement(part_el, "measure", number=str(mi + 1))
            src_staff = p1_meas[mi] if mi < len(p1_meas) else (
                p2_meas[mi] if mi < len(p2_meas) else None
            )
            if mi == 0:
                src = p1_meas[0] if p1_meas else None
                attrs = ET.SubElement(meas, "attributes")
                ET.SubElement(attrs, "divisions").text = _divisions(src) or "4"
                key = ET.SubElement(attrs, "key")
                ET.SubElement(key, "fifths").text = _fifths(src) or "0"
                time = ET.SubElement(attrs, "time")
                ET.SubElement(time, "senza-misura")
                clef_el = ET.SubElement(attrs, "clef")
                upper = voice[0] in "SA"
                ET.SubElement(clef_el, "sign").text = "G" if upper else "F"
                ET.SubElement(clef_el, "line").text = "2" if upper else "4"
            # Cue/directions alleen op sopraan (zoals MVSA-export).
            if voice == "S" and src_staff is not None:
                for el in src_staff:
                    if local(el.tag) == "direction":
                        direction = copy.deepcopy(el)
                        _set_element_staff(direction, "1")
                        meas.append(direction)
            primaries = [
                n for n in voice_streams[voice][mi] if not _has_chord(n)
            ]
            if not primaries:
                rest = ET.SubElement(meas, "note")
                ET.SubElement(rest, "rest")
                ET.SubElement(rest, "duration").text = "16"
                ET.SubElement(rest, "voice").text = "1"
                ET.SubElement(rest, "type").text = "whole"
                ET.SubElement(rest, "staff").text = "1"
            else:
                soprano = [
                    n for n in voice_streams["S"][mi] if not _has_chord(n)
                ]
                for idx, note in enumerate(primaries):
                    n = copy.deepcopy(note)
                    _normalize_playback_note(n)
                    if voice != "S":
                        _ensure_lyrics_from(n, soprano, idx)
                    meas.append(n)
            _copy_barlines(meas, src_staff, is_last=(mi == n_meas - 1))

    return new_root


# Stemnamen per balk, van hoog naar laag, als er meer dan twee lijnen zijn.
_UPPER_NAMES = {
    1: ["S"],
    2: ["S", "A"],
    3: ["S", "A", "A2"],
    4: ["S", "S2", "A", "A2"],
}
_LOWER_NAMES = {
    1: ["B"],
    2: ["T", "B"],
    3: ["T", "B", "B2"],
    4: ["T", "T2", "B", "B2"],
}


def _line_names(table: dict[int, list[str]], count: int) -> list[str]:
    if count == 0:
        return []
    if count not in table:
        raise ValueError(
            f"{count} stemmen op een notenbalk; meer dan 4 kan niet naar .mvsa."
        )
    return list(table[count])


def _voice_chords(meas: ET.Element | None) -> dict[int, list[list[ET.Element]]]:
    """Per MusicXML-voice de noten van een maat, samenklanken bij elkaar."""
    voices: dict[int, list[list[ET.Element]]] = {}
    if meas is None:
        return voices
    for note in meas:
        if local(note.tag) != "note" or any(local(c.tag) == "grace" for c in note):
            continue
        groups = voices.setdefault(_voice_num(note) or 1, [])
        if _has_chord(note) and groups:
            groups[-1].append(note)
        else:
            groups.append([note])
    return voices


def _staff_lines(measures: list[ET.Element]) -> list[tuple[int, int]]:
    """Melodielijnen op een balk als ``(voice, rang in de samenklank)``.

    Rang 0 is de hoogste toon; lijnen staan van hoog naar laag.
    """
    sizes: dict[int, int] = {}
    for meas in measures:
        for voice, groups in _voice_chords(meas).items():
            sizes[voice] = max(sizes.get(voice, 1), *(len(g) for g in groups))
    return [(v, rank) for v in sorted(sizes) for rank in range(sizes[v])]


def _lines_in_measure(
    meas: ET.Element | None, lines: list[tuple[int, int]]
) -> list[list[ET.Element]]:
    """Noten per lijn. Ontbreekt een voice in deze maat: zingt mee met de buur."""
    voices = _voice_chords(meas)
    result: list[list[ET.Element] | None] = []
    for voice, rank in lines:
        if voice not in voices:
            result.append(None)
            continue
        notes = []
        for group in voices[voice]:
            high_to_low = sorted(group, key=lambda n: _note_midi(n) or 0, reverse=True)
            pick = high_to_low[min(rank, len(high_to_low) - 1)]
            notes.append(_playback_voice_note(pick, lyrics_from=group[0]))
        result.append(notes)
    for i, notes in enumerate(result):
        if notes is None:
            near = [result[j] for j in range(i - 1, -1, -1)] + result[i + 1 :]
            result[i] = next((n for n in near if n is not None), [])
    return result


def _ensure_monophonic_parts(root: ET.Element) -> None:
    """Elke body-part: één balk, voice 1, geen chord-leden / backup / forward."""
    for _pid, part in _iter_parts(root):
        for meas in (el for el in part if local(el.tag) == "measure"):
            _ensure_monophonic_measure(meas)


def _ensure_monophonic_measure(meas: ET.Element) -> None:
    for child in list(meas):
        tag = local(child.tag)
        if tag in {"backup", "forward"}:
            meas.remove(child)
            continue
        if tag == "attributes":
            _ensure_monophonic_attributes(child)
            continue
        if tag == "direction":
            _set_element_staff(child, "1")
            continue
        if tag != "note":
            continue
        if _has_chord(child):
            meas.remove(child)
            continue
        _normalize_playback_note(child)


def _ensure_monophonic_attributes(attrs: ET.Element) -> None:
    for child in list(attrs):
        tag = local(child.tag)
        if tag == "staves":
            attrs.remove(child)
        elif tag == "clef" and child.get("number") not in (None, "1"):
            attrs.remove(child)


def _normalize_playback_note(note: ET.Element) -> None:
    """Zet ``<voice>1</voice>`` en ``<staff>1</staff>``; verwijder ``<chord/>``.

    Staff/voice worden niet achteraan geplakt (dat zette ``<staff>`` ná
    ``<lyric>`` → Coria translation failed). Daarna canonieke kindvolgorde.
    """
    from .musicxml_coria_timing import canonicalize_note_children

    for ch in list(note):
        if local(ch.tag) == "chord":
            note.remove(ch)
    voice_el = None
    staff_el = None
    for ch in note:
        tag = local(ch.tag)
        if tag == "voice":
            voice_el = ch
        elif tag == "staff":
            staff_el = ch
    if voice_el is None:
        voice_el = ET.Element("voice")
        note.append(voice_el)
    voice_el.text = "1"
    if staff_el is None:
        staff_el = ET.Element("staff")
        note.append(staff_el)
    staff_el.text = "1"
    canonicalize_note_children(note)


def _set_element_staff(el: ET.Element, staff: str) -> None:
    staff_el = None
    for ch in el:
        if local(ch.tag) == "staff":
            staff_el = ch
            break
    if staff_el is None:
        ET.SubElement(el, "staff").text = staff
    else:
        staff_el.text = staff


def _split_staff_measure(
    meas: ET.Element | None,
) -> tuple[list[ET.Element], list[ET.Element]]:
    """Split one staff measure into (upper, lower) — voices or Capella chords.

    MuseScore SATB-on-two-staves uses voices 1/2 on staff 1 and 5/6 on staff 2;
    the lowest voice number is treated as upper, the rest as lower.

    Capella-achtige SA/TB (één voice + ``<chord/>``-leden op één stok): hoogste
    toon → upper (S/T), laagste → lower (A/B). Lyrics van de primaire noot
    gaan mee naar beide stromen (M3; import leest lyrics van S). Één losse
    noot zonder chord → unisono op beide. Octaven *binnen* een al gesplitste
    voice (proper SATB) blijven hier ongemoeid; monofone cleanup (M18) haalt
    die chord-leden later weg.
    """
    if meas is None:
        return [], []
    notes = [n for n in meas if local(n.tag) == "note"]
    voice_nums = sorted(
        {v for n in notes if (v := _voice_num(n)) is not None}
    )
    if len(voice_nums) >= 2:
        upper_v = voice_nums[0]
        upper = [n for n in notes if (_voice_num(n) or upper_v) == upper_v]
        lower = [n for n in notes if (_voice_num(n) or upper_v) != upper_v]
        return upper, lower
    return _split_capella_chord_notes(notes)


def _split_capella_chord_notes(
    notes: list[ET.Element],
) -> tuple[list[ET.Element], list[ET.Element]]:
    """Split a single-voice note stream into (upper, lower) by pitch height."""
    upper: list[ET.Element] = []
    lower: list[ET.Element] = []
    i = 0
    while i < len(notes):
        n = notes[i]
        if _is_rest(n):
            u = _strip_chord_voice(n)
            upper.append(u)
            lower.append(copy.deepcopy(u))
            i += 1
            continue
        group = [n]
        j = i + 1
        while j < len(notes) and _has_chord(notes[j]):
            group.append(notes[j])
            j += 1
        u_note, l_note = _capella_chord_to_voices(group)
        upper.append(u_note)
        lower.append(l_note)
        i = j
    return upper, lower


def _capella_chord_to_voices(
    group: list[ET.Element],
) -> tuple[ET.Element, ET.Element]:
    """Highest pitch → upper stem; lowest → lower; lyrics copied to both."""
    lyric_src = next((n for n in group if _note_has_lyric(n)), None)
    pitched: list[tuple[ET.Element, int]] = []
    for n in group:
        if _is_rest(n):
            continue
        midi = _note_midi(n)
        if midi is not None:
            pitched.append((n, midi))
    if not pitched:
        u = _playback_voice_note(group[0], lyrics_from=lyric_src)
        return u, copy.deepcopy(u)
    pitched.sort(key=lambda item: item[1])
    low_n = pitched[0][0]
    high_n = pitched[-1][0]
    if low_n is high_n:
        u = _playback_voice_note(high_n, lyrics_from=lyric_src)
        return u, copy.deepcopy(u)
    return (
        _playback_voice_note(high_n, lyrics_from=lyric_src),
        _playback_voice_note(low_n, lyrics_from=lyric_src),
    )


def _playback_voice_note(
    note: ET.Element, *, lyrics_from: ET.Element | None
) -> ET.Element:
    """Deep-copy without ``<chord/>``; ensure lyrics for muted/solo parts."""
    n = _strip_chord_voice(note)
    if lyrics_from is not None and not _note_has_lyric(n):
        for child in lyrics_from:
            if local(child.tag) == "lyric":
                n.append(copy.deepcopy(child))
    return n


def _note_has_lyric(note: ET.Element) -> bool:
    return any(local(c.tag) == "lyric" for c in note)


_STEP_SEMITONE = {
    "C": 0,
    "D": 2,
    "E": 4,
    "F": 5,
    "G": 7,
    "A": 9,
    "B": 11,
}


def _note_midi(note: ET.Element) -> int | None:
    pitch = next((c for c in note if local(c.tag) == "pitch"), None)
    if pitch is None:
        return None
    step = None
    octave = None
    alter = 0
    for child in pitch:
        tag = local(child.tag)
        if tag == "step":
            step = (child.text or "").strip().upper()
        elif tag == "octave":
            try:
                octave = int((child.text or "").strip())
            except ValueError:
                return None
        elif tag == "alter":
            try:
                alter = int(float((child.text or "0").strip()))
            except ValueError:
                alter = 0
    if step not in _STEP_SEMITONE or octave is None:
        return None
    return (octave + 1) * 12 + _STEP_SEMITONE[step] + alter


def _ensure_lyrics_from(
    note: ET.Element, soprano_notes: list[ET.Element], index: int
) -> None:
    if any(local(c.tag) == "lyric" for c in note):
        return
    if index < 0 or index >= len(soprano_notes):
        return
    for child in soprano_notes[index]:
        if local(child.tag) == "lyric":
            note.append(copy.deepcopy(child))


def _merge_measure_notes(
    dest: ET.Element,
    upper_m: ET.Element | None,
    lower_m: ET.Element | None,
    *,
    lyrics: bool,
) -> None:
    """Merge two playback parts into one staff: voice 1 up, backup, voice 2 down."""
    u_notes = (
        [n for n in upper_m if local(n.tag) == "note"] if upper_m is not None else []
    )
    l_notes = (
        [n for n in lower_m if local(n.tag) == "note"] if lower_m is not None else []
    )
    u_clean = [_strip_chord_voice(n) for n in u_notes]
    l_clean = [_strip_chord_voice(n) for n in l_notes]
    if not u_clean and not l_clean:
        rest = ET.SubElement(dest, "note")
        ET.SubElement(rest, "rest")
        ET.SubElement(rest, "duration").text = "16"
        ET.SubElement(rest, "type").text = "whole"
        ET.SubElement(rest, "voice").text = "1"
        return

    total_u = 0
    for n in u_clean:
        if not lyrics:
            for child in list(n):
                if local(child.tag) == "lyric":
                    n.remove(child)
        _set_voice_stem(n, voice=1, stem="up")
        dest.append(n)
        dur = _note_duration(n)
        if dur is not None:
            total_u += int(dur)

    if u_clean and l_clean:
        backup = ET.SubElement(dest, "backup")
        ET.SubElement(backup, "duration").text = str(total_u or 16)

    for n in l_clean:
        for child in list(n):
            if local(child.tag) == "lyric":
                n.remove(child)
        _set_voice_stem(n, voice=2, stem="down")
        dest.append(n)


def _set_voice_stem(note: ET.Element, *, voice: int, stem: str) -> None:
    had_none_stem = any(
        local(c.tag) == "stem" and (c.text or "") == "none" for c in note
    )
    had_notehead = any(local(c.tag) == "notehead" for c in note)
    for child in list(note):
        tag = local(child.tag)
        if tag in {"voice", "stem", "chord"}:
            note.remove(child)
    v = ET.Element("voice")
    v.text = str(voice)
    note.append(v)
    stem_el = ET.Element("stem")
    stem_el.text = "none" if (had_none_stem or had_notehead) else stem
    note.append(stem_el)


def _strip_chord_voice(note: ET.Element) -> ET.Element:
    n = copy.deepcopy(note)
    for child in list(n):
        if local(child.tag) in {"chord", "backup"}:
            n.remove(child)
    return n


def _voice_num(note: ET.Element) -> int | None:
    for c in note:
        if local(c.tag) == "voice" and c.text and c.text.isdigit():
            return int(c.text)
    return None


def _is_rest(note: ET.Element) -> bool:
    return any(local(c.tag) == "rest" for c in note)


def _has_chord(note: ET.Element) -> bool:
    return any(local(c.tag) == "chord" for c in note)


def _note_duration(note: ET.Element) -> str | None:
    for c in note:
        if local(c.tag) == "duration":
            return c.text
    return None


def _score_parts(root: ET.Element) -> list[str]:
    pl = next((c for c in root if local(c.tag) == "part-list"), None)
    if pl is None:
        return []
    return [
        el.get("id") or ""
        for el in pl
        if local(el.tag) == "score-part"
    ]


def _iter_parts(root: ET.Element):
    for el in root:
        if local(el.tag) == "part":
            yield el.get("id") or "", el


def _clear_part_names(root: ET.Element) -> None:
    pl = next((c for c in root if local(c.tag) == "part-list"), None)
    if pl is None:
        return
    for sp in pl:
        if local(sp.tag) != "score-part":
            continue
        for child in list(sp):
            if local(child.tag) in {"part-name", "part-abbreviation"}:
                child.text = ""


def _set_playback_part_names(root: ET.Element) -> None:
    """Backward-compatible alias: names + canonieke piano-MIDI."""
    _normalize_playback_part_list(root)


def _normalize_playback_part_list(root: ET.Element) -> None:
    """Zet Soprano…Bass-namen én piano-MIDI op P1–P4 (checklist M8)."""
    pl = next((c for c in root if local(c.tag) == "part-list"), None)
    if pl is None:
        return
    for sp in pl:
        if local(sp.tag) != "score-part":
            continue
        pid = sp.get("id") or ""
        if pid not in _PLAYBACK_PART_NAMES:
            continue
        name, abbr = _PLAYBACK_PART_NAMES[pid]
        pn = next((c for c in sp if local(c.tag) == "part-name"), None)
        pa = next((c for c in sp if local(c.tag) == "part-abbreviation"), None)
        if pn is None:
            pn = ET.SubElement(sp, "part-name")
        if pa is None:
            pa = ET.SubElement(sp, "part-abbreviation")
        pn.text = name
        pa.text = abbr
        _set_piano_midi(sp, pid)


def _set_piano_midi(score_part: ET.Element, part_id: str) -> None:
    """Replace instrumentatie op één score-part door canonieke piano."""
    for child in list(score_part):
        if local(child.tag) in _MIDI_CHILD_TAGS:
            score_part.remove(child)
    instrument_id = f"{part_id}-I1"
    channel = _PLAYBACK_CHANNELS.get(part_id, 1)
    score_instrument = ET.SubElement(
        score_part, "score-instrument", id=instrument_id
    )
    ET.SubElement(score_instrument, "instrument-name")
    ET.SubElement(score_instrument, "instrument-sound").text = _PLAYBACK_MIDI_SOUND
    ET.SubElement(score_part, "midi-device", id=instrument_id, port="1")
    midi_instrument = ET.SubElement(
        score_part, "midi-instrument", id=instrument_id
    )
    ET.SubElement(midi_instrument, "midi-channel").text = str(channel)
    ET.SubElement(midi_instrument, "midi-program").text = _PLAYBACK_MIDI_PROGRAM
    ET.SubElement(midi_instrument, "volume").text = _PLAYBACK_MIDI_VOLUME
    ET.SubElement(midi_instrument, "pan").text = _PLAYBACK_MIDI_PAN


def _work_title(root: ET.Element) -> str:
    for el in root.iter():
        if local(el.tag) == "work-title" and (el.text or "").strip():
            return el.text.strip()
    return "score"


def _bar_style_of(meas: ET.Element | None) -> str:
    if meas is None:
        return "regular"
    for bar in meas:
        if local(bar.tag) != "barline":
            continue
        if bar.get("location", "right") not in (None, "right"):
            continue
        for child in bar:
            if local(child.tag) == "bar-style" and (child.text or "").strip():
                return child.text.strip()
    return "regular"


def _copy_barlines(
    dest: ET.Element,
    src: ET.Element | None,
    *,
    is_last: bool = False,
) -> None:
    """Kopieer linker/rechter ``<barline>`` inclusief ``<repeat>`` (Coria-playback)."""
    barlines: list[ET.Element] = []
    if src is not None:
        barlines = [el for el in src if local(el.tag) == "barline"]
    if not barlines:
        style = "light-heavy" if is_last else "regular"
        bl = ET.SubElement(dest, "barline", location="right")
        ET.SubElement(bl, "bar-style").text = style
        return
    for bl in barlines:
        dest.append(copy.deepcopy(bl))
    if is_last:
        # Zorg dat de laatste maat een slotstreep houdt als bron alleen ``regular`` had.
        right = next(
            (
                b
                for b in dest
                if local(b.tag) == "barline"
                and b.get("location", "right") in (None, "right")
            ),
            None,
        )
        if right is not None and _bar_style_of(dest) == "regular":
            style_el = next(
                (c for c in right if local(c.tag) == "bar-style"),
                None,
            )
            if style_el is None:
                style_el = ET.SubElement(right, "bar-style")
            style_el.text = "light-heavy"


def _divisions(meas: ET.Element | None) -> str | None:
    if meas is None:
        return None
    for el in meas.iter():
        if local(el.tag) == "divisions" and el.text:
            return el.text
    return None


def _fifths(meas: ET.Element | None) -> str | None:
    if meas is None:
        return None
    for el in meas.iter():
        if local(el.tag) == "fifths" and el.text is not None:
            return el.text
    return None


def _serialize(root: ET.Element) -> str:
    # ElementTree does not keep DOCTYPE; fine for MuseScore / our importer.
    xml = ET.tostring(root, encoding="unicode")
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + xml
