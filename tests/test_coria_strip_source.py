"""Coria sanitize must strip identification/source (source+encoding crash)."""

from __future__ import annotations

from xml.etree import ElementTree as ET

from vsa.musicxml_coria_timing import (
    CORIA_FORBIDDEN_TAGS,
    _insert_accidental,
    canonicalize_note_children,
    reorder_identification_encoding_before_misc,
    sanitize_coria_importer,
    strip_coria_identification_source,
)


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


SAMPLE = """\
<?xml version="1.0" encoding="UTF-8"?>
<score-partwise version="3.1">
  <identification>
    <rights>CC BY-SA 4.0</rights>
    <source>Hemelum (koorinstructie)</source>
    <encoding>
      <software>test</software>
    </encoding>
  </identification>
  <part-list>
    <score-part id="P1">
      <part-name>Vocal</part-name>
      <score-instrument id="P1-I1">
        <instrument-name>Voice</instrument-name>
        <instrument-sound>keyboard.piano.grand</instrument-sound>
      </score-instrument>
      <midi-instrument id="P1-I1">
        <midi-channel>1</midi-channel>
        <midi-program>1</midi-program>
      </midi-instrument>
    </score-part>
  </part-list>
  <part id="P1">
    <measure number="1">
      <attributes>
        <divisions>4</divisions>
        <key><fifths>0</fifths></key>
        <time><beats>4</beats><beat-type>4</beat-type></time>
        <clef><sign>G</sign><line>2</line></clef>
      </attributes>
      <note>
        <pitch><step>C</step><octave>4</octave></pitch>
        <duration>4</duration>
        <voice>1</voice>
        <type>quarter</type>
      </note>
    </measure>
  </part>
</score-partwise>
"""

MISC_BEFORE_ENCODING = """\
<?xml version="1.0" encoding="UTF-8"?>
<score-partwise version="3.1">
  <identification>
    <creator type="composer">Traditioneel</creator>
    <rights>CC BY-SA 4.0</rights>
    <miscellaneous>
      <miscellaneous-field name="bron">koormap Hemelum</miscellaneous-field>
      <miscellaneous-field name="vsa-generator">mvsa-products</miscellaneous-field>
    </miscellaneous>
    <encoding>
      <encoding-date>2026-10-04</encoding-date>
      <software>mvsa-products</software>
    </encoding>
  </identification>
  <part-list>
    <score-part id="P1">
      <part-name>Soprano</part-name>
      <score-instrument id="P1-I1">
        <instrument-name></instrument-name>
        <instrument-sound>keyboard.piano.grand</instrument-sound>
      </score-instrument>
      <midi-instrument id="P1-I1">
        <midi-channel>1</midi-channel>
        <midi-program>1</midi-program>
        <volume>78.7402</volume>
        <pan>0</pan>
      </midi-instrument>
    </score-part>
  </part-list>
  <part id="P1">
    <measure number="1">
      <attributes>
        <divisions>4</divisions>
        <key><fifths>-1</fifths></key>
        <time><senza-misura/></time>
        <clef><sign>G</sign><line>2</line></clef>
      </attributes>
      <note>
        <pitch><step>B</step><alter>-1</alter><octave>4</octave></pitch>
        <duration>4</duration>
        <voice>1</voice>
        <type>quarter</type>
        <notehead>none</notehead>
      </note>
    </measure>
  </part>
</score-partwise>
"""


def test_strip_moves_source_to_misc_bron() -> None:
    root = ET.fromstring(SAMPLE)
    assert strip_coria_identification_source(root) == 1
    ident = next(c for c in root if _local(c.tag) == "identification")
    assert not any(_local(c.tag) == "source" for c in ident)
    bron = [
        c
        for misc in ident
        if _local(misc.tag) == "miscellaneous"
        for c in misc
        if _local(c.tag) == "miscellaneous-field" and c.get("name") == "bron"
    ]
    assert len(bron) == 1
    assert bron[0].text == "Hemelum (koorinstructie)"








def test_sanitize_reorders_encoding_before_misc_and_strips_notehead() -> None:
    root = ET.fromstring(MISC_BEFORE_ENCODING)
    sanitize_coria_importer(root)
    ident = next(c for c in root if _local(c.tag) == "identification")
    tags = [_local(c.tag) for c in ident]
    assert tags.index("encoding") < tags.index("miscellaneous")
    assert not any(_local(el.tag) == "notehead" for el in root.iter())


def test_reorder_helper_and_forbidden_includes_notehead() -> None:
    assert "notehead" in CORIA_FORBIDDEN_TAGS
    root = ET.fromstring(MISC_BEFORE_ENCODING)
    ident = next(c for c in root if _local(c.tag) == "identification")
    assert reorder_identification_encoding_before_misc(ident) is True
    tags = [_local(c.tag) for c in ident]
    assert tags.index("encoding") < tags.index("miscellaneous")
    assert reorder_identification_encoding_before_misc(ident) is False




def test_canonicalize_note_children_lyric_before_staff() -> None:
    note = ET.fromstring(
        "<note>"
        "<pitch><step>C</step><octave>4</octave></pitch>"
        "<duration>2</duration><voice>1</voice><type>quarter</type>"
        "<lyric number='1'><syllabic>single</syllabic><text>La</text></lyric>"
        "<staff>1</staff>"
        "</note>"
    )
    assert canonicalize_note_children(note) is True
    tags = [_local(c.tag) for c in note]
    assert tags.index("staff") < tags.index("lyric")
    assert canonicalize_note_children(note) is False


def test_insert_accidental_after_dot_not_between_type_and_dot() -> None:
    note = ET.fromstring(
        "<note>"
        "<pitch><step>D</step><alter>1</alter><octave>4</octave></pitch>"
        "<duration>6</duration><voice>1</voice><type>half</type>"
        "<dot/>"
        "</note>"
    )
    _insert_accidental(note, "sharp")
    tags = [_local(c.tag) for c in note]
    assert tags.index("type") < tags.index("dot") < tags.index("accidental")


def test_apply_playback_accidentals_strips_redundant() -> None:
    """Herhaalde <accidental> in één maat → alleen eerste blijft."""
    from vsa.musicxml_coria_timing import apply_playback_accidentals

    root = ET.fromstring(
        """
        <score-partwise>
          <part-list><score-part id="P1"><part-name>A</part-name></score-part></part-list>
          <part id="P1">
            <measure number="1">
              <attributes><key><fifths>-1</fifths></key></attributes>
              <note>
                <pitch><step>F</step><alter>1</alter><octave>4</octave></pitch>
                <duration>4</duration><type>quarter</type>
                <accidental>sharp</accidental>
              </note>
              <note>
                <pitch><step>F</step><alter>1</alter><octave>4</octave></pitch>
                <duration>4</duration><type>quarter</type>
                <accidental>sharp</accidental>
              </note>
            </measure>
          </part>
        </score-partwise>
        """
    )
    apply_playback_accidentals(root)
    notes = list(root.iter("note"))
    assert notes[0].findtext("accidental") == "sharp"
    assert notes[1].find("accidental") is None
