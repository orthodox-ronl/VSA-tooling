"""Tests voor de eigen audio-generator (playback-MusicXML -> wav -> mp3)."""

from __future__ import annotations

import subprocess
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pytest

from vsa import audio_synth
from vsa.audio_export import AudioExportError, export_musicxml_to_audio
from vsa.audio_trim import find_ffmpeg, wav_duration_seconds

FFMPEG = find_ffmpeg()

# Maat 1: tempo 120; Cis5 achtste, rust achtste, A4 (halve noot, gebonden).
# Maat 2: tempo 60; gebonden A4 (kwart), sierlijke B4, akkoord C4/E4 (kwart).
_XML = """\
<?xml version="1.0" encoding="UTF-8"?>
<score-partwise version="3.1">
  <part-list>
    <score-part id="P1"><part-name>S</part-name>
      <midi-instrument id="i1"><midi-channel>1</midi-channel>
      <midi-program>1</midi-program></midi-instrument></score-part>
  </part-list>
  <part id="P1">
    <measure number="1">
      <attributes><divisions>2</divisions></attributes>
      <direction><sound tempo="120"/></direction>
      <note><pitch><step>C</step><alter>1</alter><octave>5</octave></pitch>
        <duration>1</duration><voice>1</voice></note>
      <note><rest/><duration>1</duration><voice>1</voice></note>
      <note><pitch><step>A</step><octave>4</octave></pitch>
        <duration>4</duration><tie type="start"/><voice>1</voice></note>
    </measure>
    <measure number="2">
      <direction><sound tempo="60"/></direction>
      <note><pitch><step>A</step><octave>4</octave></pitch>
        <duration>2</duration><tie type="stop"/><voice>1</voice></note>
      <note><grace/><pitch><step>B</step><octave>4</octave></pitch>
        <voice>1</voice></note>
      <note><pitch><step>C</step><octave>4</octave></pitch>
        <duration>2</duration><voice>1</voice></note>
      <note><chord/><pitch><step>E</step><octave>4</octave></pitch>
        <duration>2</duration><voice>1</voice></note>
    </measure>
  </part>
</score-partwise>
"""


@pytest.fixture
def xml_file(tmp_path: Path) -> Path:
    p = tmp_path / "t.musicxml"
    p.write_text(_XML, encoding="utf-8")
    return p


def test_parse_noten_ties_akkoord_en_sierlijke_noot(xml_file: Path) -> None:
    notes, tempo = audio_synth.parse_playback(xml_file)
    by_midi = {(n.midi, n.start_q): n for n in notes}
    # Cis5 (73) op kwart 0, een achtste.
    assert by_midi[(73, 0.0)].dur_q == pytest.approx(0.5)
    # A4 (69): gebonden over de maatgrens: 2 + 1 kwarten, start op kwart 1.
    assert by_midi[(69, 1.0)].dur_q == pytest.approx(3.0)
    assert len([n for n in notes if n.midi == 69]) == 1
    # Akkoord C4/E4 begint tegelijk, op kwart 3 + 1 = 4; de sierlijke noot
    # (B4 = 71) klinkt niet en schuift niets op.
    assert by_midi[(60, 4.0)].dur_q == pytest.approx(1.0)
    assert by_midi[(64, 4.0)].dur_q == pytest.approx(1.0)
    assert 71 not in {n.midi for n in notes}
    assert tempo == [(0.0, 120.0), (3.0, 60.0)]


def test_tijd_volgt_tempowijzigingen() -> None:
    sec = audio_synth.time_function([(0.0, 120.0), (4.0, 60.0)])
    assert sec(0.0) == pytest.approx(0.0)
    assert sec(4.0) == pytest.approx(2.0)  # 4 kwarten op 120
    assert sec(6.0) == pytest.approx(4.0)  # + 2 kwarten op 60


def test_toonhoogte_klopt_en_niveau(xml_file: Path) -> None:
    notes, tempo = audio_synth.parse_playback(xml_file)
    a4 = [n for n in notes if n.midi == 69]
    mix = audio_synth.render_notes(a4, tempo, klanken=None)
    assert float(np.max(np.abs(mix))) == pytest.approx(audio_synth.PEAK, rel=1e-3)
    # A4 begint op 0,5 s (kwart 1 op tempo 120).
    seg = mix[int(0.6 * audio_synth.SAMPLE_RATE) : int(1.1 * audio_synth.SAMPLE_RATE)]
    spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg))))
    freq = np.argmax(spec) * audio_synth.SAMPLE_RATE / len(seg)
    assert freq == pytest.approx(440.0, abs=3.0)


def test_geen_noten_geeft_duidelijke_fout(tmp_path: Path) -> None:
    p = tmp_path / "leeg.musicxml"
    p.write_text(
        '<?xml version="1.0"?><score-partwise><part-list/></score-partwise>',
        encoding="utf-8",
    )
    with pytest.raises(audio_synth.SynthError):
        audio_synth.parse_playback(p)


@pytest.mark.skipif(FFMPEG is None, reason="ffmpeg ontbreekt")
def test_engine_eigen_maakt_mp3_zonder_musescore(xml_file: Path, tmp_path: Path) -> None:
    out = tmp_path / "t.mp3"
    with patch(
        "vsa.audio_export.convert_with_musescore",
        side_effect=AssertionError("MuseScore mag niet gebruikt worden"),
    ):
        export_musicxml_to_audio(
            xml_file, out, engine="eigen", allow_noncanonical=True
        )
    assert out.is_file() and out.stat().st_size > 1000


def test_onbekende_engine(xml_file: Path, tmp_path: Path) -> None:
    with pytest.raises(AudioExportError, match="engine"):
        export_musicxml_to_audio(
            xml_file, tmp_path / "t.mp3", engine="bestaat-niet", allow_noncanonical=True
        )


@pytest.mark.skipif(FFMPEG is None, reason="ffmpeg ontbreekt")
def test_samples_worden_omgerekend_naar_gevraagde_toon(tmp_path: Path) -> None:
    folder = tmp_path / "klanken" / audio_synth.PIANO_MAP
    folder.mkdir(parents=True)
    # Sample: 2 s sinus op C4 (midi 60, 261.63 Hz) als mp3.
    subprocess.run(
        [
            str(FFMPEG), "-v", "error", "-y", "-f", "lavfi", "-i",
            "sine=frequency=261.63:duration=2", str(folder / "60.mp3"),
        ],
        check=True,
    )
    inst = audio_synth.make_instrument(1, tmp_path / "klanken")
    assert isinstance(inst, audio_synth.SamplePiano)
    klank = inst.klank(67, 1.0)  # G4 = 392.0 Hz, een kwint omhoog
    seg = klank[2000:30000]
    spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg))))
    freq = np.argmax(spec) * audio_synth.SAMPLE_RATE / len(seg)
    assert freq == pytest.approx(392.0, abs=4.0)


@pytest.mark.skipif(FFMPEG is None, reason="ffmpeg ontbreekt")
def test_wav_duur_volgt_noten(xml_file: Path, tmp_path: Path) -> None:
    wav = tmp_path / "t.wav"
    audio_synth.render_musicxml_to_wav(xml_file, wav)
    # Einde laatste noot: kwart 5 = 3 kwarten op 120 (1,5 s) + 2 op 60 (2 s).
    assert wav_duration_seconds(wav) == pytest.approx(
        3.5 + audio_synth.TAIL_SECONDS, abs=0.1
    )


_HERHALING = """\
<?xml version="1.0" encoding="UTF-8"?>
<score-partwise version="3.1">
  <part-list><score-part id="P1"><part-name>S</part-name></score-part></part-list>
  <part id="P1">
    <measure number="1">
      <attributes><divisions>1</divisions></attributes>
      <direction><sound tempo="60"/></direction>
      <barline location="left"><repeat direction="forward"/></barline>
      <note><pitch><step>C</step><octave>4</octave></pitch><duration>2</duration></note>
    </measure>
    <measure number="2">
      <note><pitch><step>D</step><octave>4</octave></pitch><duration>2</duration></note>
      <barline location="right">%s</barline>
    </measure>
    <measure number="3">
      <note><pitch><step>E</step><octave>4</octave></pitch><duration>2</duration></note>
    </measure>
  </part>
</score-partwise>
"""


def test_herhalingsteken_wordt_twee_keer_gespeeld(tmp_path: Path) -> None:
    p = tmp_path / "h.musicxml"
    p.write_text(_HERHALING % '<repeat direction="backward"/>', encoding="utf-8")
    notes, tempo = audio_synth.parse_playback(p)
    assert [(n.midi, n.start_q) for n in sorted(notes, key=lambda n: n.start_q)] == [
        (60, 0.0), (62, 2.0), (60, 4.0), (62, 6.0), (64, 8.0),
    ]
    # Het tempo staat bij elke keer dat maat 1 klinkt opnieuw in de kaart.
    assert tempo == [(0.0, 60.0), (4.0, 60.0)]


def test_volta_geeft_duidelijke_fout(tmp_path: Path) -> None:
    p = tmp_path / "v.musicxml"
    p.write_text(_HERHALING % '<ending number="1" type="stop"/>', encoding="utf-8")
    with pytest.raises(audio_synth.SynthError, match="ending"):
        audio_synth.parse_playback(p)


def test_default_engine_is_eigen() -> None:
    from vsa.audio_export import DEFAULT_AUDIO_ENGINE

    assert DEFAULT_AUDIO_ENGINE == "eigen"


def test_opgegeven_klankenmap_zonder_piano_geeft_fout(tmp_path: Path) -> None:
    with pytest.raises(audio_synth.SynthError, match="salamander-grand-piano"):
        audio_synth.find_klanken_dir(tmp_path)


def test_omgevingsvariabele_zonder_piano_geeft_fout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(audio_synth.KLANKEN_ENV, str(tmp_path))
    with pytest.raises(audio_synth.SynthError, match=audio_synth.KLANKEN_ENV):
        audio_synth.find_klanken_dir(None)
