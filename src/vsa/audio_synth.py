"""Eigen audio-generator: playback-MusicXML -> wav, zonder MuseScore.

Leest de noten uit de playback-MusicXML (zelfde bestand dat nu naar MuseScore
gaat), zet ze met de tempo-aanwijzingen om naar seconden en mixt ze met een
instrument (piano uit samples, of een ingebouwde synth als er geen samples
zijn). Het resultaat is een tijdelijke ``.wav``; knippen van sleepstilte en
mp3/ogg-codering blijven in :mod:`vsa.audio_trim`.

Bewust klein: de weg door het stuk (herhalingen, volta's, D.S./D.C., Fine,
coda) en de pauzes volgen :mod:`vsa.score_route` (zelfde regels als de
oefenspeler); geen dynamiek, geen ornamenten. Een ``midi-program`` per partij kiest het
instrument; onbekende programma's klinken als piano.
"""

from __future__ import annotations

import io
import os
import subprocess
import sys
import wave
import zipfile
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np

from .audio_trim import AudioTrimError, require_ffmpeg
from .score_route import PAUZE_TELLEN, RouteMaat, loop_route

SAMPLE_RATE = 44100
DEFAULT_TEMPO = 120.0
#: Omgevingsvariabele met de map met samples (zie ``--klanken``).
KLANKEN_ENV = "VSA_KLANKEN_DIR"
PIANO_MAP = "salamander-grand-piano"
TAIL_SECONDS = 1.5
#: Piekniveau (-12 dBFS): zelfde luidheid als de bestaande MuseScore-mp3's
#: in de bibliotheek (gemeten piek rond -12 dB, gemiddeld rond -28 dB).
PEAK = 0.25

_STEP_SEMITONES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


class SynthError(RuntimeError):
    """Iets is mis met de MusicXML of de samples."""


@dataclass(frozen=True)
class Note:
    start_q: float  # kwartnoten sinds begin
    dur_q: float
    midi: int
    part: int
    program: int  # 1-based MIDI-programma (1 = piano)


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _read_xml(path: Path) -> ET.Element:
    path = Path(path)
    data = path.read_bytes()
    if path.suffix.lower() == ".mxl" or data[:2] == b"PK":
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            name = None
            if "META-INF/container.xml" in zf.namelist():
                container = ET.fromstring(zf.read("META-INF/container.xml"))
                for el in container.iter():
                    if _local(el.tag) == "rootfile" and el.get("full-path"):
                        name = el.get("full-path")
                        break
            if name is None:
                names = [n for n in zf.namelist() if n.lower().endswith(".xml")]
                names = [n for n in names if not n.startswith("META-INF")]
                if not names:
                    raise SynthError(f"Geen MusicXML in {path.name}")
                name = names[0]
            data = zf.read(name)
    text = data.decode("utf-8-sig")
    # DOCTYPE weghalen: ElementTree hoeft de DTD niet te kennen.
    import re

    text = re.sub(r"<!DOCTYPE[^>]*>", "", text)
    return ET.fromstring(text)


def _child(el: ET.Element, name: str) -> ET.Element | None:
    for c in el:
        if _local(c.tag) == name:
            return c
    return None


def _children(el: ET.Element, name: str) -> list[ET.Element]:
    return [c for c in el if _local(c.tag) == name]


def _text(el: ET.Element | None, default: str = "") -> str:
    return (el.text or default).strip() if el is not None else default


def _midi_of(pitch: ET.Element) -> int:
    step = _text(_child(pitch, "step"))
    octave = int(_text(_child(pitch, "octave")))
    alter = float(_text(_child(pitch, "alter"), "0") or 0)
    if step not in _STEP_SEMITONES:
        raise SynthError(f"Onbekende toonnaam {step!r}")
    return int(round(12 * (octave + 1) + _STEP_SEMITONES[step] + alter))


@dataclass
class _Measure:
    length_q: float = 0.0
    notes: list[tuple[float, float, int, int, bool, bool]] = field(default_factory=list)
    tempos: list[tuple[float, float]] = field(default_factory=list)
    route: RouteMaat = field(default_factory=RouteMaat)
    #: Posities (kwart vanaf de maat) waar een cesuur een tel stilte geeft.
    cesuur: list[float] = field(default_factory=list)
    rust_op: list[float] = field(default_factory=list)


def _lees_klank(m: _Measure, sound: ET.Element, pos_q: float) -> None:
    """``<sound>``: tempo en sprongtekens (segno, coda, Fine, D.S./D.C.)."""
    if sound.get("tempo"):
        m.tempos.append((pos_q, float(sound.get("tempo"))))
    if sound.get("segno"):
        m.route.segno = True
    if sound.get("coda"):
        m.route.coda = True
    if sound.get("fine"):
        m.route.fine = True
    if sound.get("tocoda"):
        m.route.naar_coda = True
    if sound.get("dalsegno"):
        m.route.ds = True
    if sound.get("dacapo"):
        m.route.dc = True


def _read_part(part: ET.Element) -> list[_Measure]:
    """Eén partij -> maten met noten (posities in kwarten vanaf de maat)."""
    divisions = 1.0
    out: list[_Measure] = []
    for measure in (m for m in part if _local(m.tag) == "measure"):
        m = _Measure()
        pos = 0.0
        max_pos = 0.0
        last_start = 0.0
        for el in measure:
            tag = _local(el.tag)
            if tag == "attributes":
                d = _child(el, "divisions")
                if d is not None:
                    divisions = float(_text(d))
            elif tag == "direction":
                for sd in el.iter():
                    if _local(sd.tag) == "sound":
                        _lees_klank(m, sd, pos / divisions)
                    elif _local(sd.tag) == "other-direction":
                        soort = _text(sd)
                        if soort == "pauze":
                            m.route.pauze = "altijd"
                            m.route.pauze_aantal += 1
                        elif soort == "pauze-na-herhaling":
                            m.route.pauze = "laatste"
                            m.route.pauze_aantal += 1
            elif tag == "sound":
                _lees_klank(m, el, pos / divisions)
            elif tag == "barline":
                for sub in el.iter():
                    t = _local(sub.tag)
                    if t == "repeat":
                        if sub.get("direction") == "forward":
                            m.route.herhaal_begin = True
                        elif sub.get("direction") == "backward":
                            m.route.herhaal_eind = int(sub.get("times") or 2)
                    elif t == "ending":
                        if sub.get("type") == "start":
                            m.route.slot_start = sub.get("number") or "1"
                        else:
                            m.route.slot_eind = True
            elif tag == "backup":
                pos -= float(_text(_child(el, "duration"), "0"))
            elif tag == "forward":
                pos += float(_text(_child(el, "duration"), "0"))
                max_pos = max(max_pos, pos)
            elif tag == "note":
                is_chord = _child(el, "chord") is not None
                is_grace = _child(el, "grace") is not None
                dur = float(_text(_child(el, "duration"), "0"))
                if not is_chord and not is_grace:
                    last_start = pos
                start = last_start if is_chord else pos
                pitch = _child(el, "pitch")
                if _child(el, "rest") is not None and not is_grace:
                    m.rust_op.append(start / divisions)
                if any(_local(c.tag) == "caesura" for c in el.iter()) and not is_grace:
                    m.cesuur.append((start + dur) / divisions)
                if pitch is not None and not is_grace and dur > 0:
                    ties = {t.get("type") for t in _children(el, "tie")}
                    m.notes.append(
                        (
                            start / divisions,
                            dur / divisions,
                            _midi_of(pitch),
                            int(_text(_child(el, "voice"), "1") or 1),
                            "start" in ties,
                            "stop" in ties,
                        )
                    )
                if not is_chord and not is_grace:
                    pos += dur
                max_pos = max(max_pos, pos)
        m.length_q = max_pos / divisions
        out.append(m)
    return out


def _cesuur_stiltes(m: _Measure) -> list[float]:
    """Cesuur: een tel stilte na de noot, tenzij er al een rust volgt."""
    return sorted(
        {
            round(q, 4)
            for q in m.cesuur
            if not any(abs(r - q) < 1e-4 for r in m.rust_op)
        }
    )


def parse_playback(path: Path) -> tuple[list[Note], list[tuple[float, float]]]:
    """Geef (noten, tempo-kaart) uit playback-MusicXML.

    De tempo-kaart is een gesorteerde lijst ``(kwartnoot-positie, bpm)``.
    Gebonden noten (``tie``) zijn samengevoegd; sierlijke noten en rusten
    leveren geen geluid. Eenvoudige herhalingstekens worden uitgespeeld
    (``repeat forward/backward``, ``times``); volta's, segno, coda en dergelijke
    geven een :class:`SynthError`.
    """
    root = _read_xml(path)
    programs: dict[str, int] = {}
    for sp in root.iter():
        if _local(sp.tag) == "score-part":
            prog = None
            for el in sp.iter():
                if _local(el.tag) == "midi-program":
                    prog = int(_text(el))
                    break
            programs[sp.get("id", "")] = prog or 1

    parts = [p for p in root if _local(p.tag) == "part"]
    read = [_read_part(p) for p in parts]
    if not read or not read[0]:
        raise SynthError("Geen noten gevonden in de playback-MusicXML")
    stappen = loop_route([m.route for m in read[0]])
    # Cesuur-stilte: per geschreven maat de unie over alle partijen.
    stiltes: list[list[float]] = []
    for mi in range(len(read[0])):
        samen: set[float] = set()
        for measures in read:
            if mi < len(measures):
                samen.update(_cesuur_stiltes(measures[mi]))
        stiltes.append(sorted(samen))
    # Tempo dat bij het begin van elke geschreven maat geldt (in schrijfvolgorde,
    # zoals in de oefenspeler), zodat een herhaling of D.S. het juiste tempo hervat.
    tempo_bij_begin: list[float | None] = []
    basis: float | None = None
    for m in read[0]:
        tempo_bij_begin.append(basis)
        for _off, bpm in sorted(m.tempos):
            basis = bpm

    notes: list[Note] = []
    tempos: dict[float, float] = {}
    for p_index, (part, measures) in enumerate(zip(parts, read, strict=True)):
        program = programs.get(part.get("id", ""), 1)
        open_ties: dict[tuple[int, int], int] = {}
        part_notes: list[Note] = []
        measure_q = 0.0
        for stap in stappen:
            mi = stap.maat
            if mi >= len(measures):
                continue
            m = measures[mi]
            gaten = stiltes[mi]

            def verschuif(off: float, eind: bool = False, gaten: list[float] = gaten) -> float:
                if eind:
                    return off + sum(1 for w in gaten if w < off - 1e-4)
                return off + sum(1 for w in gaten if w <= off + 1e-4)

            if p_index == 0:
                if tempo_bij_begin[mi] is not None:
                    tempos[round(measure_q, 6)] = tempo_bij_begin[mi]
                for off, bpm in m.tempos:
                    tempos[round(measure_q + verschuif(off), 6)] = bpm
            for off, dur_q, midi, voice, tie_start, tie_stop in m.notes:
                start_q = measure_q + verschuif(off)
                dur_q = verschuif(off + dur_q, eind=True) - verschuif(off)
                key = (voice, midi)
                idx = open_ties.get(key)
                if tie_stop and idx is not None:
                    prev = part_notes[idx]
                    part_notes[idx] = Note(
                        prev.start_q,
                        start_q + dur_q - prev.start_q,
                        prev.midi,
                        prev.part,
                        prev.program,
                    )
                else:
                    part_notes.append(Note(start_q, dur_q, midi, p_index, program))
                    idx = len(part_notes) - 1
                if tie_start:
                    open_ties[key] = idx
                else:
                    open_ties.pop(key, None)
            measure_q += m.length_q + len(gaten)
            if stap.wacht:
                measure_q += PAUZE_TELLEN * max(1, m.route.pauze_aantal)
        notes.extend(part_notes)
    if not notes:
        raise SynthError("Geen noten gevonden in de playback-MusicXML")
    return notes, sorted(tempos.items())


def time_function(tempo_map: list[tuple[float, float]]) -> Callable[[float], float]:
    """Kwartnoot-positie -> seconden, met tempowijzigingen."""
    points = [(q, bpm) for q, bpm in tempo_map if bpm > 0]
    if not points or points[0][0] > 0:
        points.insert(0, (0.0, points[0][1] if points else DEFAULT_TEMPO))
    starts: list[float] = []
    secs: list[float] = []
    t = 0.0
    for i, (q, bpm) in enumerate(points):
        if i > 0:
            pq, pbpm = points[i - 1]
            t += (q - pq) * 60.0 / pbpm
        starts.append(q)
        secs.append(t)

    def seconds(q: float) -> float:
        i = max(0, int(np.searchsorted(starts, q, side="right")) - 1)
        return secs[i] + (q - starts[i]) * 60.0 / points[i][1]

    return seconds


# --- instrumenten -----------------------------------------------------------


class Instrument:
    """Maakt de klank van één noot: ``klank(midi, dur_s) -> float32``."""

    release_s = 0.25

    def klank(self, midi: int, dur_s: float) -> np.ndarray:  # pragma: no cover
        raise NotImplementedError


def _fade_out(buf: np.ndarray, start: int, length: int) -> None:
    """Zet de staart vanaf ``start`` om in een lineaire fade en kap af."""
    end = min(len(buf), start + length)
    if start >= len(buf):
        return
    n = end - start
    if n > 0:
        buf[start:end] *= np.linspace(1.0, 0.0, n, dtype=np.float32)
    buf[end:] = 0.0


class SynthPiano(Instrument):
    """Ingebouwde reserve-klank: gedempte partialen (geen samples nodig)."""

    release_s = 0.2

    def klank(self, midi: int, dur_s: float) -> np.ndarray:
        freq = 440.0 * 2.0 ** ((midi - 69) / 12.0)
        n = int((dur_s + self.release_s) * SAMPLE_RATE) + 1
        t = np.arange(n, dtype=np.float32) / SAMPLE_RATE
        decay = 0.9 + 0.09 * (midi - 21)  # hogere tonen sterven sneller uit
        out = np.zeros(n, dtype=np.float32)
        for k in range(1, 9):
            f = freq * k * (1.0 + 0.0004 * k * k)
            if f > SAMPLE_RATE / 2.2:
                break
            out += (1.0 / k**1.3) * np.sin(2 * np.pi * f * t) * np.exp(
                -t * decay * (0.6 + 0.25 * k)
            )
        out *= np.minimum(1.0, t / 0.004)
        _fade_out(out, int(dur_s * SAMPLE_RATE), int(self.release_s * SAMPLE_RATE))
        return out.astype(np.float32)


def _decode_mp3(path: Path) -> np.ndarray:
    ffmpeg = require_ffmpeg()
    proc = subprocess.run(
        [
            str(ffmpeg), "-v", "error", "-i", str(path),
            "-f", "f32le", "-ac", "1", "-ar", str(SAMPLE_RATE), "-",
        ],
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise SynthError(f"Sample niet te lezen: {path.name}")
    return np.frombuffer(proc.stdout, dtype=np.float32).copy()


class SamplePiano(Instrument):
    """Piano uit korte opnames (``<midi>.mp3``), omgerekend naar de gevraagde toon."""

    release_s = 0.2

    def __init__(self, folder: Path):
        files = {}
        for f in Path(folder).glob("*.mp3"):
            if f.stem.isdigit():
                files[int(f.stem)] = f
        if not files:
            raise SynthError(f"Geen samples (<nootnummer>.mp3) in {folder}")
        self._files = files
        self._cache: dict[int, np.ndarray] = {}

    def _sample(self, root: int) -> np.ndarray:
        if root not in self._cache:
            self._cache[root] = _decode_mp3(self._files[root])
        return self._cache[root]

    def klank(self, midi: int, dur_s: float) -> np.ndarray:
        root = min(self._files, key=lambda r: (abs(r - midi), r))
        ratio = 2.0 ** ((midi - root) / 12.0)
        src = self._sample(root)
        n = int((dur_s + self.release_s) * SAMPLE_RATE) + 1
        idx = np.arange(n, dtype=np.float64) * ratio
        valid = idx < len(src) - 1
        out = np.zeros(n, dtype=np.float32)
        i0 = idx[valid].astype(np.int64)
        frac = (idx[valid] - i0).astype(np.float32)
        out[valid] = src[i0] * (1.0 - frac) + src[i0 + 1] * frac
        _fade_out(out, int(dur_s * SAMPLE_RATE), int(self.release_s * SAMPLE_RATE))
        return out


def find_klanken_dir(explicit: Path | None = None) -> Path | None:
    """Zoek de map met samples: argument, ``VSA_KLANKEN_DIR``, of niets.

    Een map die je zelf opgeeft (argument of omgevingsvariabele) moet de
    piano-samples bevatten; anders volgt een duidelijke fout in plaats van
    stilletjes de reserve-klank.
    """
    for bron, cand in (("--klanken", explicit), (KLANKEN_ENV, os.environ.get(KLANKEN_ENV))):
        if cand:
            p = Path(cand)
            if not (p / PIANO_MAP).is_dir():
                raise SynthError(
                    f"{bron}: geen map '{PIANO_MAP}' in {p}. "
                    "Geef de map met instrument-samples op (daarin "
                    f"{PIANO_MAP}/<nootnummer>.mp3), of laat hem weg voor de "
                    "ingebouwde reserve-klank."
                )
            return p
    return None


def make_instrument(program: int, klanken: Path | None) -> Instrument:
    """Instrument voor een MIDI-programma (nu: alles klinkt als piano)."""
    if klanken is not None and (klanken / PIANO_MAP).is_dir():
        return SamplePiano(klanken / PIANO_MAP)
    return SynthPiano()


# --- mixen ------------------------------------------------------------------


def render_notes(
    notes: list[Note],
    tempo_map: list[tuple[float, float]],
    *,
    klanken: Path | None = None,
) -> np.ndarray:
    """Mix alle noten tot één mono-spoor (float32, genormaliseerd)."""
    seconds = time_function(tempo_map)
    instruments: dict[int, Instrument] = {}
    events = []
    end = 0.0
    for n in notes:
        t0 = seconds(n.start_q)
        t1 = seconds(n.start_q + n.dur_q)
        events.append((n, t0, max(t1 - t0, 0.05)))
        end = max(end, t1)
    total = int((end + TAIL_SECONDS) * SAMPLE_RATE) + 1
    mix = np.zeros(total, dtype=np.float32)
    for n, t0, dur in events:
        inst = instruments.get(n.program)
        if inst is None:
            inst = instruments[n.program] = make_instrument(n.program, klanken)
        sound = inst.klank(n.midi, dur)
        a = int(t0 * SAMPLE_RATE)
        b = min(total, a + len(sound))
        mix[a:b] += sound[: b - a]
    peak = float(np.max(np.abs(mix))) if len(mix) else 0.0
    if peak > 0:
        mix *= PEAK / peak
    return mix


def write_wav(samples: np.ndarray, out: Path) -> Path:
    """Schrijf mono-samples als 16-bit stereo-wav (zelfde spoor links/rechts)."""
    pcm = (np.clip(samples, -1.0, 1.0) * 32767.0).astype("<i2")
    stereo = np.repeat(pcm[:, None], 2, axis=1)
    with wave.open(str(out), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SAMPLE_RATE)
        w.writeframes(stereo.tobytes())
    return Path(out)


def render_musicxml_to_wav(
    source: Path, out_wav: Path, *, klanken: Path | None = None
) -> Path:
    """Playback-MusicXML -> wav (zonder MuseScore)."""
    try:
        notes, tempo_map = parse_playback(Path(source))
        klanken = find_klanken_dir(klanken)
        if klanken is None:
            print(
                "Let op: geen instrument-samples gevonden (--klanken of "
                f"{KLANKEN_ENV}); de ingebouwde reserve-klank wordt gebruikt.",
                file=sys.stderr,
            )
        samples = render_notes(notes, tempo_map, klanken=klanken)
    except AudioTrimError as exc:
        raise SynthError(str(exc)) from exc
    return write_wav(samples, Path(out_wav))
