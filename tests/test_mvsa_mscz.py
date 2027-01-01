"""Tests for mvsa → MSCZ (via MuseScore CLI)."""

from __future__ import annotations

import re
import zipfile
from pathlib import Path
from unittest.mock import patch

import pytest

from vsa.musescore_cli import (
    MuseScoreNotFoundError,
    find_musescore,
    require_musescore,
)
from vsa.mvsa_mscz import MvsaMsczError, export_mvsa_to_mscz

EXAMPLES = Path(__file__).resolve().parents[1] / "examples" / "mvsa"
# Schets-secties (schets3-oct-doremi, …) staan in het test-fixture.
ALLELUIA = EXAMPLES / "test-alleluia-toon-8.mvsa"
MUSESCORE = find_musescore()


def test_require_musescore_override_missing(tmp_path: Path):
    with pytest.raises(MuseScoreNotFoundError):
        require_musescore(override=tmp_path / "nope.exe")


def test_export_mscz_without_musescore_raises(tmp_path: Path):
    out = tmp_path / "out.mscz"
    with patch("vsa.mvsa_mscz.require_musescore", side_effect=MuseScoreNotFoundError("x")):
        with pytest.raises(MvsaMsczError, match="x"):
            export_mvsa_to_mscz(ALLELUIA, out, section_id="schets3-oct-doremi")


@pytest.mark.skipif(MUSESCORE is None, reason="MuseScore niet geïnstalleerd")
def test_export_alleluia_section_to_mscz(tmp_path: Path):
    out = tmp_path / "alleluia.mscz"
    keep = tmp_path / "alleluia.mxl"
    export_mvsa_to_mscz(
        ALLELUIA,
        out,
        section_id="schets3-oct-doremi",
        keep_mxl=keep,
    )
    assert out.is_file()
    assert out.stat().st_size > 500
    assert keep.is_file()
    from vsa.mvsa_import import read_musicxml_file

    mxl_text = read_musicxml_file(keep)
    assert mxl_text.count('<part id="') == 2
    assert "Soprano" not in mxl_text
    with zipfile.ZipFile(out) as archive:
        names = archive.namelist()
        mscx_name = next(n for n in names if n.endswith(".mscx"))
        mscx = archive.read(mscx_name).decode("utf-8")
    assert mscx.count("<Part id=") == 2 or mscx.count('<Part id="') == 2
    assert "Soprano" not in mscx
    assert "Alto" not in mscx
    compact = mscx.replace(" ", "")
    assert "firstSystemInstNameVisibility>0<" in compact
    assert "subsSystemInstNameVisibility>0<" in compact
    assert "pageWidth>8.26772<" in compact
    assert "minSystemDistance>8<" in compact
    assert "lastSystemFillLimit>0<" in compact


def test_fix_ds_al_fine_play_until(tmp_path: Path):
    from vsa.mscz_partituur import apply_partituur_mscz_conventions

    mscx = (
        '<?xml version="1.0"?>'
        "<museScore><Score><Style></Style>"
        "<Marker><text><b>Fine</b></text><label>fine</label></Marker>"
        "<Jump><text><b>D.S. al Fine</b></text>"
        "<jumpTo>segno</jumpTo>"
        "<playUntil>end</playUntil>"
        "<continueAt></continueAt></Jump>"
        "</Score></museScore>"
    )
    path = tmp_path / "nav.mscz"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("t.mscx", mscx)
    apply_partituur_mscz_conventions(path)
    with zipfile.ZipFile(path) as zf:
        out = zf.read("t.mscx").decode("utf-8")
    assert "<playUntil>fine</playUntil>" in out
    assert "<playUntil>end</playUntil>" not in out


def test_reposition_left_nav_markers_segno_not_fine(tmp_path: Path):
    """S20: Segno/Coda krijgen offset; Fine blijft onaangeraakt."""
    from vsa.mscz_partituur import apply_partituur_mscz_conventions

    mscx = (
        '<?xml version="1.0"?>'
        "<museScore><Score><Style></Style>"
        "<Marker>"
        "<style>repeat_left</style>"
        "<text><sym>segno</sym></text>"
        "<label>segno</label>"
        "<markerType>segno</markerType>"
        "</Marker>"
        "<Marker>"
        "<style>repeat_right</style>"
        "<text><b>Fine</b></text>"
        "<label>fine</label>"
        "</Marker>"
        "<Marker>"
        "<style>repeat_left</style>"
        "<text><sym>coda</sym></text>"
        "<label>coda</label>"
        "<markerType>coda</markerType>"
        "</Marker>"
        "</Score></museScore>"
    )
    path = tmp_path / "nav-offset.mscz"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("t.mscx", mscx)
    apply_partituur_mscz_conventions(path)
    with zipfile.ZipFile(path) as zf:
        out = zf.read("t.mscx").decode("utf-8")
    markers = re.findall(r"<Marker>.*?</Marker>", out, flags=re.DOTALL)
    assert len(markers) == 3
    segno, fine, coda = markers
    assert "<label>segno</label>" in segno
    assert "<autoplace>0</autoplace>" in segno
    assert '<offset x="3.5" y="-2.5"/>' in segno
    assert "<label>fine</label>" in fine
    assert "<offset" not in fine
    assert "<label>coda</label>" in coda
    assert '<offset x="3.5" y="-2.5"/>' in coda


def test_apply_partituur_style_on_minimal_mscz(tmp_path: Path):
    from vsa.mscz_partituur import apply_partituur_mscz_conventions

    mscx = (
        '<?xml version="1.0"?>'
        "<museScore><Score><Style>"
        "<pageWidth>1</pageWidth>"
        "</Style>"
        "<Part><longName>Soprano</longName>"
        "<Instrument><longName>Soprano</longName>"
        "<shortName>S</shortName><trackName>Soprano</trackName>"
        "</Instrument></Part>"
        "<Tempo><tempo>2.1667</tempo>"
        "<text>quarter = 130</text></Tempo>"
        "</Score></museScore>"
    )
    path = tmp_path / "t.mscz"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("t.mscx", mscx)
    apply_partituur_mscz_conventions(path)
    with zipfile.ZipFile(path) as zf:
        out = zf.read("t.mscx").decode("utf-8")
    assert "<longName></longName>" in out
    assert "<pageWidth>8.26772</pageWidth>" in out
    assert "<minSystemDistance>8</minSystemDistance>" in out
    assert "<lyricsOddFontFace>Source Sans 3</lyricsOddFontFace>" in out
    assert "<Tempo>" in out
    assert "<visible>0</visible>" in out
    assert "<tempo>2.1667</tempo>" in out


def test_system_distance_style_override(tmp_path: Path):
    from vsa.mscz_partituur import (
        MsczPartituurError,
        apply_partituur_mscz_conventions,
        build_system_distance_style_overrides,
    )

    overrides = build_system_distance_style_overrides(
        min_system_distance=10,
        max_system_distance=18.5,
    )
    assert overrides == {
        "minSystemDistance": "10",
        "maxSystemDistance": "18.5",
    }
    mscx = (
        '<?xml version="1.0"?>'
        "<museScore><Score><Style>"
        "<minSystemDistance>8</minSystemDistance>"
        "</Style><Part></Part></Score></museScore>"
    )
    path = tmp_path / "dist.mscz"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("dist.mscx", mscx)
    apply_partituur_mscz_conventions(path, style_overrides=overrides)
    with zipfile.ZipFile(path) as zf:
        out = zf.read("dist.mscx").decode("utf-8")
    assert "<minSystemDistance>10</minSystemDistance>" in out
    assert "<maxSystemDistance>18.5</maxSystemDistance>" in out

    with pytest.raises(MsczPartituurError, match="kleiner"):
        build_system_distance_style_overrides(
            min_system_distance=20,
            max_system_distance=10,
        )
    with pytest.raises(MsczPartituurError, match="> 0"):
        build_system_distance_style_overrides(min_system_distance=0)


def test_system_distance_rejected_with_plain_layout():
    with pytest.raises(MvsaMsczError, match="plain"):
        export_mvsa_to_mscz(
            Path("unused.mvsa"),
            Path("out.mscz"),
            layout="plain",
            min_system_distance=12,
        )


def test_pad_lyric_word_gaps_in_mscx():
    from vsa.mscz_partituur import pad_lyric_word_gaps_in_mscx

    nbsp = "\u00a0"
    src = (
        "<Lyrics><text>des</text></Lyrics>"
        "<Lyrics><ticks_f>1/4</ticks_f><text>heils</text></Lyrics>"
        "<Lyrics><syllabic>begin</syllabic><text>ne</text></Lyrics>"
        "<Lyrics><syllabic>end</syllabic><text>men</text></Lyrics>"
        f"<Lyrics><text>al{nbsp}</text></Lyrics>"
    )
    out = pad_lyric_word_gaps_in_mscx(src)
    assert f"<text>des{nbsp}</text>" in out
    assert f"<text>heils{nbsp}</text>" in out
    assert "<text>ne</text>" in out  # begin: geen pad
    assert f"<text>men{nbsp}</text>" in out
    assert f"<text>al{nbsp}</text>" in out


def test_enforce_svg_lyric_word_gaps():
    from vsa.svg_lyric_gaps import enforce_svg_lyric_word_gaps

    # Twee lyrics die elkaar raken (spatium≈100 via staff lines).
    staff = (
        '<polyline class="StaffLines" points="0,0 100,0" />'
        '<polyline class="StaffLines" points="0,100 100,100" />'
        '<polyline class="StaffLines" points="0,200 100,200" />'
        '<polyline class="StaffLines" points="0,300 100,300" />'
        '<polyline class="StaffLines" points="0,400 100,400" />'
    )
    # bbox A: x 0..50; B: x 52..100 → gap 2, spatium 100 → te krap
    svg = (
        f"<svg>{staff}"
        '<path class="Lyrics" d="M0,500 L50,500 L50,520 L0,520 Z"/>'
        '<path class="Lyrics" d="M52,500 L100,500 L100,520 L52,520 Z"/>'
        "</svg>"
    )
    out = enforce_svg_lyric_word_gaps(svg, min_gap_spatium=0.45)
    assert 'transform="translate(' in out
    assert "Lyrics" in out


def test_compact_style_preset():
    from vsa.mscz_partituur import (
        COMPACT_LYRICS_MIN_BOTTOM_DISTANCE,
        COMPACT_LYRICS_MIN_DISTANCE,
        COMPACT_LYRICS_MIN_TOP_DISTANCE,
        COMPACT_MAX_SYSTEM_DISTANCE,
        COMPACT_MEASURE_SPACING,
        COMPACT_MIN_SYSTEM_DISTANCE,
        COMPACT_PAGE_MARGIN_BOTTOM_MM,
        COMPACT_PAGE_MARGIN_TOP_MM,
        apply_compact_style_preset,
        build_partituur_style_overrides,
        tall_compact_svg_style_overrides,
    )

    filled = apply_compact_style_preset(
        {
            "min_system_distance": None,
            "max_system_distance": None,
            "page_margin_top_mm": None,
            "page_margin_bottom_mm": None,
            "lyrics_min_top_distance": None,
            "lyrics_min_bottom_distance": None,
            "lyrics_min_distance": None,
            "lyrics_font": None,
            "measure_spacing": None,
        }
    )
    assert filled["min_system_distance"] == COMPACT_MIN_SYSTEM_DISTANCE
    assert filled["max_system_distance"] == COMPACT_MAX_SYSTEM_DISTANCE
    assert filled["page_margin_top_mm"] == COMPACT_PAGE_MARGIN_TOP_MM
    assert filled["page_margin_bottom_mm"] == COMPACT_PAGE_MARGIN_BOTTOM_MM
    assert filled["lyrics_min_top_distance"] == COMPACT_LYRICS_MIN_TOP_DISTANCE
    assert filled["lyrics_min_bottom_distance"] == COMPACT_LYRICS_MIN_BOTTOM_DISTANCE
    assert filled["lyrics_min_distance"] == COMPACT_LYRICS_MIN_DISTANCE
    assert filled["measure_spacing"] == COMPACT_MEASURE_SPACING

    # Expliciete min wint; ontbrekende max = compact, tenzij die < min → dan = min
    partial = apply_compact_style_preset(
        {
            "min_system_distance": 5.0,
            "max_system_distance": None,
            "page_margin_top_mm": 8.0,
            "page_margin_bottom_mm": None,
            "lyrics_min_top_distance": 0.5,
            "measure_spacing": 1.9,
        }
    )
    assert partial["min_system_distance"] == 5.0
    assert partial["max_system_distance"] == COMPACT_MAX_SYSTEM_DISTANCE
    assert partial["page_margin_top_mm"] == 8.0
    assert partial["page_margin_bottom_mm"] == COMPACT_PAGE_MARGIN_BOTTOM_MM
    assert partial["lyrics_min_top_distance"] == 0.5
    assert partial["lyrics_min_bottom_distance"] == COMPACT_LYRICS_MIN_BOTTOM_DISTANCE
    assert partial["measure_spacing"] == 1.9

    # Expliciete min hoger dan compact-max → max wordt opgetrokken tot min
    raised = apply_compact_style_preset(
        {"min_system_distance": 10.0, "max_system_distance": None}
    )
    assert raised["min_system_distance"] == 10.0
    assert raised["max_system_distance"] == 10.0

    # Alleen max hoger → meer lucht; min blijft compact tenzij max < min
    airier = apply_compact_style_preset(
        {"min_system_distance": None, "max_system_distance": 9.0}
    )
    assert airier["min_system_distance"] == COMPACT_MIN_SYSTEM_DISTANCE
    assert airier["max_system_distance"] == 9.0

    overrides = build_partituur_style_overrides(
        **{
            k: filled[k]
            for k in (
                "min_system_distance",
                "max_system_distance",
                "page_margin_top_mm",
                "page_margin_bottom_mm",
                "lyrics_min_top_distance",
                "lyrics_min_bottom_distance",
                "lyrics_min_distance",
                "measure_spacing",
            )
        }
    )
    assert overrides["minSystemDistance"] == "7"
    assert overrides["maxSystemDistance"] == "7"
    assert overrides["measureSpacing"] == "1.6"
    assert overrides["lyricsMinTopDistance"] == "0.1"
    assert overrides["lyricsMinBottomDistance"] == "0.1"
    assert "pageOddTopMargin" in overrides

    tall = tall_compact_svg_style_overrides()
    assert tall["minSystemDistance"] == "7"
    assert tall["maxSystemDistance"] == "7"
    assert tall["measureSpacing"] == "1.6"
    assert tall["minNoteDistance"] == "0.75"
    assert tall["lyricsOddFontFace"] == "Source Sans 3"
    assert tall["lyricsOddFontSpatiumDependent"] == "0"


def test_style_overrides_synced_to_score_style_mss(tmp_path: Path):
    from vsa.mscz_partituur import apply_partituur_mscz_conventions

    mscx = (
        '<?xml version="1.0"?>'
        "<museScore><Score><Style>"
        "<minSystemDistance>8</minSystemDistance>"
        "</Style><Part></Part></Score></museScore>"
    )
    mss = (
        '<?xml version="1.0"?>'
        '<museScore version="4.70"><Style>'
        "<minSystemDistance>8.5</minSystemDistance>"
        "<lyricsMinTopDistance>1</lyricsMinTopDistance>"
        "</Style></museScore>"
    )
    path = tmp_path / "sync.mscz"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("sync.mscx", mscx)
        zf.writestr("score_style.mss", mss)
    apply_partituur_mscz_conventions(
        path,
        style_overrides={
            "minSystemDistance": "2",
            "maxSystemDistance": "2",
            "lyricsMinTopDistance": "0.1",
        },
    )
    with zipfile.ZipFile(path) as zf:
        out_mss = zf.read("score_style.mss").decode("utf-8")
        out_mscx = zf.read("sync.mscx").decode("utf-8")
    assert "<minSystemDistance>2</minSystemDistance>" in out_mscx
    assert "<minSystemDistance>2</minSystemDistance>" in out_mss
    assert "<lyricsMinTopDistance>0.1</lyricsMinTopDistance>" in out_mss


def test_staff_distance_style_override(tmp_path: Path):
    from vsa.mscz_partituur import (
        MsczPartituurError,
        apply_partituur_mscz_conventions,
        build_partituur_style_overrides,
    )

    overrides = build_partituur_style_overrides(staff_distance=4.5)
    assert overrides == {
        "staffDistance": "4.5",
        "akkoladeDistance": "4.5",
        "maxAkkoladeDistance": "4.5",
    }
    mscx = (
        '<?xml version="1.0"?>'
        "<museScore><Score><Style>"
        "<staffDistance>7</staffDistance>"
        "</Style><Part></Part></Score></museScore>"
    )
    path = tmp_path / "staff.mscz"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("staff.mscx", mscx)
    apply_partituur_mscz_conventions(path, style_overrides=overrides)
    with zipfile.ZipFile(path) as zf:
        out = zf.read("staff.mscx").decode("utf-8")
    assert "<staffDistance>4.5</staffDistance>" in out
    assert "<akkoladeDistance>4.5</akkoladeDistance>" in out
    assert "<maxAkkoladeDistance>4.5</maxAkkoladeDistance>" in out

    with pytest.raises(MsczPartituurError, match="> 0"):
        build_partituur_style_overrides(staff_distance=0)


def test_page_margin_style_override(tmp_path: Path):
    from vsa.mscz_partituur import (
        MsczPartituurError,
        apply_partituur_mscz_conventions,
        build_partituur_style_overrides,
    )

    # 5 mm → inches ≈ 0.19685; 0 mm allowed
    overrides = build_partituur_style_overrides(
        page_margin_top_mm=5,
        page_margin_bottom_mm=0,
    )
    assert overrides["pageOddTopMargin"] == "0.19685"
    assert overrides["pageEvenTopMargin"] == "0.19685"
    assert overrides["pageOddBottomMargin"] == "0"
    assert overrides["pageEvenBottomMargin"] == "0"

    mscx = (
        '<?xml version="1.0"?>'
        "<museScore><Score><Style>"
        "<pageOddTopMargin>0.590551</pageOddTopMargin>"
        "</Style><Part></Part></Score></museScore>"
    )
    path = tmp_path / "margins.mscz"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("margins.mscx", mscx)
    apply_partituur_mscz_conventions(path, style_overrides=overrides)
    with zipfile.ZipFile(path) as zf:
        out = zf.read("margins.mscx").decode("utf-8")
    assert "<pageOddTopMargin>0.19685</pageOddTopMargin>" in out
    assert "<pageOddBottomMargin>0</pageOddBottomMargin>" in out

    with pytest.raises(MsczPartituurError, match=">= 0"):
        build_partituur_style_overrides(page_margin_top_mm=-1)


def test_measure_spacing_style_override(tmp_path: Path):
    from vsa.mscz_partituur import (
        MsczPartituurError,
        apply_partituur_mscz_conventions,
        build_partituur_style_overrides,
    )

    overrides = build_partituur_style_overrides(measure_spacing=1.8)
    assert overrides == {"measureSpacing": "1.8"}
    mscx = (
        '<?xml version="1.0"?>'
        "<museScore><Score><Style>"
        "<measureSpacing>1.2</measureSpacing>"
        "</Style><Part></Part></Score></museScore>"
    )
    path = tmp_path / "sp.mscz"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("sp.mscx", mscx)
    apply_partituur_mscz_conventions(path, style_overrides=overrides)
    with zipfile.ZipFile(path) as zf:
        out = zf.read("sp.mscx").decode("utf-8")
    assert "<measureSpacing>1.8</measureSpacing>" in out
    with pytest.raises(MsczPartituurError, match="> 0"):
        build_partituur_style_overrides(measure_spacing=0)


def test_lyrics_and_cue_font_style_overrides(tmp_path: Path):
    from vsa.mscz_partituur import (
        MsczPartituurError,
        apply_partituur_mscz_conventions,
        build_partituur_style_overrides,
    )

    overrides = build_partituur_style_overrides(
        lyrics_font="DejaVu Sans",
        lyrics_font_size=15,
        cue_font="Georgia",
        cue_font_size=11,
    )
    assert overrides["lyricsOddFontFace"] == "DejaVu Sans"
    assert overrides["lyricsEvenFontSize"] == "15"
    assert overrides["systemTextFontFace"] == "Georgia"
    assert overrides["staffTextFontSize"] == "11"

    mscx = (
        '<?xml version="1.0"?>'
        "<museScore><Score><Style></Style><Part></Part></Score></museScore>"
    )
    path = tmp_path / "fonts.mscz"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("fonts.mscx", mscx)
    apply_partituur_mscz_conventions(path, style_overrides=overrides)
    with zipfile.ZipFile(path) as zf:
        out = zf.read("fonts.mscx").decode("utf-8")
    assert "<lyricsOddFontFace>DejaVu Sans</lyricsOddFontFace>" in out
    assert "<systemTextFontFace>Georgia</systemTextFontFace>" in out
    assert "<staffTextFontSize>11</staffTextFontSize>" in out

    with pytest.raises(MsczPartituurError, match="leeg"):
        build_partituur_style_overrides(lyrics_font="  ")
    with pytest.raises(MsczPartituurError, match="> 0"):
        build_partituur_style_overrides(cue_font_size=0)
    with pytest.raises(MvsaMsczError, match="plain"):
        export_mvsa_to_mscz(
            Path("unused.mvsa"),
            Path("out.mscz"),
            layout="plain",
            lyrics_font="Arial",
        )


def test_promote_tekst_staff_text_to_system_text(tmp_path: Path):
    from vsa.mscz_partituur import apply_partituur_mscz_conventions

    mscx = (
        '<?xml version="1.0"?>'
        "<museScore><Score><Style></Style>"
        "<StaffText><text>P: Gezegend … der eeuwen</text></StaffText>"
        "<StaffText><text>andere tekst</text></StaffText>"
        "</Score></museScore>"
    )
    path = tmp_path / "t.mscz"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("t.mscx", mscx)
    apply_partituur_mscz_conventions(
        path, system_texts=["P: Gezegend … der eeuwen"]
    )
    with zipfile.ZipFile(path) as zf:
        out = zf.read("t.mscx").decode("utf-8")
    assert "<SystemText><text>P: Gezegend … der eeuwen</text></SystemText>" in out
    assert "<StaffText><text>andere tekst</text></StaffText>" in out


def test_promote_tekst_matches_br_ellipsis(tmp_path: Path):
    """MuseScore zet ``\\n`` om naar ``<br/>``; promote moet dat matchen."""
    from vsa.mscz_partituur import apply_partituur_mscz_conventions

    mscx = (
        '<?xml version="1.0"?>'
        "<museScore><Score><Style></Style>"
        '<Staff id="1">'
        "<Measure><voice>"
        "<Chord><durationType>whole</durationType></Chord>"
        "</voice>"
        "<StaffText><text>P: Gezegend<br/>... der eeuwen</text></StaffText>"
        "</Measure>"
        "</Staff>"
        "</Score></museScore>"
    )
    path = tmp_path / "t.mscz"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("t.mscx", mscx)
    apply_partituur_mscz_conventions(
        path, system_texts=["P: Gezegend ... der eeuwen"]
    )
    with zipfile.ZipFile(path) as zf:
        out = zf.read("t.mscx").decode("utf-8")
    assert "<SystemText>" in out
    assert "<StaffText>" not in out
    assert "Gezegend" in out


def test_tekst_leading_spaces_preserved_in_system_text(tmp_path: Path):
    """S19: spaties in ``@tekst \"…\"`` blijven (NBSP) in SystemText."""
    from vsa.mscz_partituur import apply_partituur_mscz_conventions
    from vsa.mvsa_musicxml import _CUE_SPACE

    cue = "   hello  world"
    mscx = (
        '<?xml version="1.0"?>'
        "<museScore><Score><Style></Style>"
        f"<StaffText><text>{cue}</text></StaffText>"
        "</Score></museScore>"
    )
    path = tmp_path / "t.mscz"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("t.mscx", mscx)
    apply_partituur_mscz_conventions(path, system_texts=[cue])
    with zipfile.ZipFile(path) as zf:
        out = zf.read("t.mscx").decode("utf-8")
    assert "<SystemText>" in out
    expected = cue.replace(" ", _CUE_SPACE)
    assert f"<text>{expected}</text>" in out
    assert "hello" in out


def test_gap_cue_spacer_rests_marks_short_rest_only_measure(tmp_path: Path):
    from vsa.mscz_partituur import apply_partituur_mscz_conventions

    mscx = (
        '<?xml version="1.0"?>'
        "<museScore><Score><Style></Style>"
        '<Staff id="1">'
        "<Measure><voice>"
        "<Rest><durationType>16th</durationType></Rest>"
        "</voice><len>1/16</len></Measure>"
        "<Measure><voice>"
        "<Chord><durationType>whole</durationType></Chord>"
        "</voice><len>1/1</len></Measure>"
        "<Measure><voice>"
        "<Rest><durationType>measure</durationType></Rest>"
        "</voice><len>1/1</len></Measure>"
        "</Staff>"
        "</Score></museScore>"
    )
    path = tmp_path / "t.mscz"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("t.mscx", mscx)
    apply_partituur_mscz_conventions(path)
    with zipfile.ZipFile(path) as zf:
        out = zf.read("t.mscx").decode("utf-8")
    # Korte rust-only maat → weg (geen mid-systeem-HBox/accolade).
    assert "<HBox>" not in out
    assert "1/16" not in out
    # Hele-noot-rust en maat met Chord onaangeraakt.
    assert out.count("<Chord>") == 1
    assert "<len>1/1</len>" in out
    # Default-colofon aanwezig.
    assert "Colofon" in out
    assert "Bibliotheek-id:" not in out


def test_hbox_before_tekst_and_strip_trailing(tmp_path: Path):
    from vsa.mscz_partituur import apply_partituur_mscz_conventions

    mscx = (
        '<?xml version="1.0"?>'
        "<museScore><Score><Style></Style>"
        '<Staff id="1">'
        "<Measure><voice>"
        "<Chord><durationType>whole</durationType></Chord>"
        "</voice></Measure>"
        "<Measure><voice>"
        "<Chord><durationType>whole</durationType></Chord>"
        "</voice>"
        "<SystemText><text>P: Laat ons de Heer</text></SystemText>"
        "</Measure>"
        "<HBox><width>1.5</width><boxAutoSize>0</boxAutoSize></HBox>"
        "</Staff>"
        "</Score></museScore>"
    )
    path = tmp_path / "t.mscz"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("t.mscx", mscx)
    apply_partituur_mscz_conventions(
        path,
        system_texts=["P: Laat ons de Heer"],
        hbox_before_texts=["P: Laat ons de Heer"],
    )
    with zipfile.ZipFile(path) as zf:
        out = zf.read("t.mscx").decode("utf-8")
    # Geen mid-systeem-HBox vóór cue; trailing HBox aan staff-eind is weg.
    assert "<HBox>" not in out
    assert "P: Laat ons de Heer" in out


def test_recite_print_conventions_breve_head_and_mute_spacers(tmp_path: Path):
    """S8/R3: ||O|| via headType; spacers visible=0 + play=0; geen breve-lengte."""
    from vsa.mscz_partituur import apply_partituur_mscz_conventions

    mscx = (
        '<?xml version="1.0"?>'
        "<museScore><Score><Style></Style>"
        '<Staff id="1">'
        '<Measure len="11/4">'
        "<voice>"
        "<Chord><durationType>quarter</durationType>"
        "<Note><pitch>70</pitch></Note></Chord>"
        "<Chord><durationType>breve</durationType><noStem>1</noStem>"
        "<Note><pitch>70</pitch></Note></Chord>"
        "<Chord><durationType>quarter</durationType><noStem>1</noStem>"
        "<Note><visible>0</visible><pitch>70</pitch></Note></Chord>"
        "<Chord><durationType>quarter</durationType>"
        "<Note><pitch>70</pitch></Note></Chord>"
        "</voice>"
        "</Measure>"
        "</Staff>"
        "</Score></museScore>"
    )
    path = tmp_path / "t.mscz"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("t.mscx", mscx)
    apply_partituur_mscz_conventions(path)
    with zipfile.ZipFile(path) as zf:
        out = zf.read("t.mscx").decode("utf-8")
    assert "<durationType>breve</durationType>" not in out
    assert "<headType>breve</headType>" in out
    assert "<play>0</play>" in out
    assert 'len="1/1"' in out or 'len="4/4"' in out


def test_mscz_non_stemless_breve_becomes_whole(tmp_path: Path):
    """Melisma-artifact durationType=breve (mét stok) → whole, niet laten staan."""
    from vsa.mscz_partituur import apply_partituur_mscz_conventions

    mscx = (
        '<?xml version="1.0"?>'
        "<museScore><Score><Style></Style>"
        '<Staff id="1">'
        '<Measure len="3/1">'
        "<voice>"
        "<Chord><durationType>whole</durationType>"
        "<Note><pitch>60</pitch></Note></Chord>"
        "<Chord><durationType>breve</durationType>"
        "<Note><pitch>60</pitch></Note></Chord>"
        "</voice>"
        "</Measure>"
        "</Staff>"
        '<Staff id="2">'
        '<Measure len="2/1">'
        "<voice>"
        "<Chord><durationType>whole</durationType>"
        "<Note><pitch>48</pitch></Note></Chord>"
        "<Chord><durationType>whole</durationType>"
        "<Note><pitch>48</pitch></Note></Chord>"
        "</voice>"
        "</Measure>"
        "</Staff>"
        "</Score></museScore>"
    )
    path = tmp_path / "t.mscz"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("t.mscx", mscx)
    apply_partituur_mscz_conventions(path)
    with zipfile.ZipFile(path) as zf:
        out = zf.read("t.mscx").decode("utf-8")
    assert "<durationType>breve</durationType>" not in out
    # Beide staves dezelfde maat-len (max van de voices).
    lens = re.findall(r'\blen="([^"]+)"', out)
    assert len(lens) >= 2
    assert lens[0] == lens[1]


def test_colophon_uses_copyright_and_bibliotheek_id(tmp_path: Path):
    from vsa.mscz_partituur import apply_partituur_mscz_conventions

    mscx = (
        '<?xml version="1.0"?>'
        "<museScore><Score><Style></Style>"
        '<Staff id="1">'
        "<Measure><voice>"
        "<Chord><durationType>whole</durationType></Chord>"
        "</voice><len>1/1</len></Measure>"
        "</Staff>"
        "</Score></museScore>"
    )
    path = tmp_path / "t.mscz"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("t.mscx", mscx)
    apply_partituur_mscz_conventions(
        path,
        copyright="Testnotice lang genoeg",
        bibliotheek_id="1a-vredeslitanie",
        title="(1a) Vredeslitanie",
        composer="Archimandriet Feofan",
        bron="Liturgikon, p.147-149",
        ondertitel="Litanie",
    )
    with zipfile.ZipFile(path) as zf:
        out = zf.read("t.mscx").decode("utf-8")
    assert "Colofon" in out
    assert "Testnotice" in out
    assert "Bibliotheek-id: 1a-vredeslitanie" in out
    assert '<metaTag name="workTitle">(1a) Vredeslitanie</metaTag>' in out
    assert "<style>title</style>" in out
    assert "<text>(1a) Vredeslitanie</text>" in out
    assert '<metaTag name="composer">Archimandriet Feofan</metaTag>' in out
    assert '<metaTag name="source">Liturgikon, p.147-149</metaTag>' in out
    assert '<metaTag name="subtitle">Litanie</metaTag>' in out
    assert "Bron: Liturgikon, p.147-149" in out
    assert "oddFooterC>" in out


def test_bron_appears_in_colophon_not_as_lyricist(tmp_path: Path):
    """``@bron`` → meta source + colofonregel; niet als lyricist in de kop."""
    from vsa.mscz_partituur import apply_partituur_mscz_conventions

    mscx = (
        '<?xml version="1.0"?>'
        "<museScore><Score><Style></Style>"
        '<Staff id="1">'
        "<Measure><voice>"
        "<Chord><durationType>whole</durationType></Chord>"
        "</voice><len>1/1</len></Measure>"
        "</Staff>"
        "</Score></museScore>"
    )
    path = tmp_path / "bron.mscz"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("bron.mscx", mscx)
    apply_partituur_mscz_conventions(
        path,
        title="Demo",
        bron="koormap Hemelum",
    )
    with zipfile.ZipFile(path) as zf:
        out = zf.read("bron.mscx").decode("utf-8")
    assert '<metaTag name="source">koormap Hemelum</metaTag>' in out
    assert "Bron: koormap Hemelum" in out
    assert "Colofon" in out
    assert '<metaTag name="lyricist">' not in out
    assert "<style>lyricist</style>" not in out


def test_tekstdichter_still_appears_as_lyricist(tmp_path: Path):
    """Echte ``@tekstdichter`` blijft lyricist; ``@bron`` alleen colofon/meta."""
    from vsa.mscz_partituur import apply_partituur_mscz_conventions

    mscx = (
        '<?xml version="1.0"?>'
        "<museScore><Score><Style></Style>"
        '<Staff id="1">'
        "<Measure><voice>"
        "<Chord><durationType>whole</durationType></Chord>"
        "</voice><len>1/1</len></Measure>"
        "</Staff>"
        "</Score></museScore>"
    )
    path = tmp_path / "both.mscz"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("both.mscx", mscx)
    apply_partituur_mscz_conventions(
        path,
        title="Demo",
        bron="koormap Hemelum",
        tekstdichter="liturgikon",
    )
    with zipfile.ZipFile(path) as zf:
        out = zf.read("both.mscx").decode("utf-8")
    assert '<metaTag name="source">koormap Hemelum</metaTag>' in out
    assert "Bron: koormap Hemelum" in out
    assert '<metaTag name="lyricist">liturgikon</metaTag>' in out
    assert "<style>lyricist</style>" in out
    assert "<text>liturgikon</text>" in out

def test_ensure_score_title_fills_empty_title_text(tmp_path: Path):
    from vsa.mscz_partituur import apply_partituur_mscz_conventions

    mscx = (
        '<?xml version="1.0"?>'
        "<museScore><Score><Style></Style>"
        '<Staff id="1">'
        "<VBox><height>10</height>"
        "<Text><style>title</style><text></text></Text>"
        "<Text><style>subtitle</style><text>ondertitel</text></Text>"
        "</VBox>"
        "<Measure><voice>"
        "<Chord><durationType>whole</durationType></Chord>"
        "</voice><len>1/1</len></Measure>"
        "</Staff>"
        "</Score></museScore>"
    )
    path = tmp_path / "t.mscz"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("t.mscx", mscx)
    apply_partituur_mscz_conventions(path, title="(1a) Vredeslitanie")
    with zipfile.ZipFile(path) as zf:
        out = zf.read("t.mscx").decode("utf-8")
    assert '<metaTag name="workTitle">(1a) Vredeslitanie</metaTag>' in out
    assert "<style>title</style><text>(1a) Vredeslitanie</text>" in out.replace("\n", "")
    assert "ondertitel" in out


def test_bibliotheek_id_from_path():
    from pathlib import Path
    from vsa.bibliotheek_id import bibliotheek_id_from_path

    p = Path("x/bibliotheek/7-kleine-intocht/zondag/hemelum/score.mscz")
    assert bibliotheek_id_from_path(p) == "7-kleine-intocht/zondag/hemelum"
    assert bibliotheek_id_from_path(Path("examples/mvsa/foo.mvsa")) is None
    # Repo root named bibliotheek must not steal content-source/bibliotheek
    nested = Path(
        "bibliotheek/content-source/bibliotheek/"
        "9-alleluia/9a-toon-1/groningen/score.mvsa"
    )
    assert bibliotheek_id_from_path(nested) == "9-alleluia/9a-toon-1/groningen"


def test_resolve_bibliotheek_id_prefers_explicit():
    from pathlib import Path
    from vsa.bibliotheek_id import resolve_bibliotheek_id

    p = Path("x/bibliotheek/a/b/c/score.mvsa")
    assert resolve_bibliotheek_id("explicit/id", p) == "explicit/id"
    assert resolve_bibliotheek_id(None, p) == "a/b/c"
    with pytest.raises(ValueError, match="leeg"):
        resolve_bibliotheek_id("  ", p)


def test_normalize_mscz_layout():
    from vsa.mscz_layout import MsczLayoutError, normalize_mscz_layout

    assert normalize_mscz_layout(None) == "partituur"
    assert normalize_mscz_layout("PLAIN") == "plain"
    with pytest.raises(MsczLayoutError):
        normalize_mscz_layout("onbekend")


def test_apply_plain_layout_leaves_mscz_unchanged(tmp_path: Path):
    from vsa.mscz_layout import apply_mscz_layout_profile

    mscx = (
        '<?xml version="1.0"?>'
        "<museScore><Score><Style>"
        "<pageWidth>1</pageWidth>"
        "</Style>"
        "<Part><longName>Soprano</longName></Part>"
        "</Score></museScore>"
    )
    path = tmp_path / "t.mscz"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("t.mscx", mscx)
    before = path.read_bytes()
    assert apply_mscz_layout_profile(path, layout="plain") == "plain"
    assert path.read_bytes() == before


def test_export_mscz_rejects_bad_layout(tmp_path: Path):
    out = tmp_path / "out.mscz"
    with pytest.raises(MvsaMsczError, match="layoutprofiel"):
        export_mvsa_to_mscz(ALLELUIA, out, layout="nope")


def test_export_pdf_without_musescore_raises(tmp_path: Path):
    from vsa.mvsa_mscz import export_mvsa_to_pdf

    out = tmp_path / "out.pdf"
    with patch("vsa.mvsa_mscz.require_musescore", side_effect=MuseScoreNotFoundError("x")):
        with pytest.raises(MvsaMsczError, match="x"):
            export_mvsa_to_pdf(ALLELUIA, out, section_id="schets3-oct-doremi")


def test_export_mscz_to_pdf_rejects_wrong_suffix(tmp_path: Path):
    from vsa.mvsa_mscz import export_mscz_to_pdf

    bogus = tmp_path / "x.mxl"
    bogus.write_bytes(b"not-mscz")
    with pytest.raises(MvsaMsczError, match=r"\.mscz"):
        export_mscz_to_pdf(bogus, tmp_path / "out.pdf")


@pytest.mark.skipif(MUSESCORE is None, reason="MuseScore niet geïnstalleerd")
def test_export_alleluia_section_to_pdf(tmp_path: Path):
    from vsa.mvsa_mscz import export_mvsa_to_pdf

    out = tmp_path / "alleluia.pdf"
    keep = tmp_path / "alleluia.mscz"
    export_mvsa_to_pdf(
        ALLELUIA,
        out,
        section_id="schets3-oct-doremi",
        keep_mscz=keep,
    )
    assert out.is_file()
    assert out.stat().st_size > 500
    assert keep.is_file()
    assert out.read_bytes()[:4] == b"%PDF"


def _minimal_mscz(tmp_path: Path, mscx: str) -> Path:
    path = tmp_path / "t.mscz"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("t.mscx", mscx)
    return path


def test_collapse_same_pitch_half_quarter_to_dotted_half(tmp_path: Path):
    """I1 half+kwart (Tie) → gestipte half in MSCZ-postprocess (leesbaar 3/4)."""
    from vsa.mscz_partituur import apply_partituur_mscz_conventions

    chord_half = (
        "<Chord>"
        "<durationType>half</durationType>"
        "<Lyrics><text>God</text></Lyrics>"
        "<Note>"
        '<Spanner type="Tie"><Tie/>'
        "<next><location><fractions>1/2</fractions></location></next>"
        "</Spanner>"
        "<pitch>67</pitch><tpc>15</tpc>"
        "</Note>"
        "</Chord>"
    )
    chord_quarter = (
        "<Chord>"
        "<durationType>quarter</durationType>"
        "<Note>"
        '<Spanner type="Tie"><Tie/>'
        "<prev><location><fractions>-1/2</fractions></location></prev>"
        "</Spanner>"
        "<pitch>67</pitch><tpc>15</tpc>"
        "</Note>"
        "</Chord>"
    )
    mscx = (
        '<?xml version="1.0"?>'
        "<museScore><Score><Style></Style>"
        '<Staff id="1">'
        '<Measure len="3/4">'
        f"<voice>{chord_half}{chord_quarter}</voice>"
        "</Measure>"
        "</Staff>"
        "</Score></museScore>"
    )
    path = _minimal_mscz(tmp_path, mscx)
    apply_partituur_mscz_conventions(path)
    with zipfile.ZipFile(path) as zf:
        out = zf.read("t.mscx").decode("utf-8")
    assert out.count("<Chord>") == 1
    assert "<dots>1</dots>" in out
    assert "<durationType>half</durationType>" in out
    assert 'type="Tie"' not in out
    # Woord-einde-lyric krijgt trailing NBSP (pad_lyric_word_gaps).
    assert "<text>God\u00a0</text>" in out


def test_collapse_preserves_pitch_change_melisma(tmp_path: Path):
    """Toonwissel-melisma (slur, verschillende pitch) blijft twee noten."""
    from vsa.mscz_partituur import apply_partituur_mscz_conventions

    a = (
        "<Chord><durationType>half</durationType>"
        "<Lyrics><text>God</text></Lyrics>"
        '<Spanner type="Slur"><Slur/><next>'
        "<location><fractions>1/2</fractions></location></next></Spanner>"
        "<Note><pitch>67</pitch><tpc>15</tpc></Note></Chord>"
    )
    b = (
        "<Chord><durationType>half</durationType>"
        '<Spanner type="Slur"><prev>'
        "<location><fractions>-1/2</fractions></location></prev></Spanner>"
        "<Note><pitch>69</pitch><tpc>17</tpc></Note></Chord>"
    )
    mscx = (
        '<?xml version="1.0"?>'
        "<museScore><Score><Style></Style>"
        '<Staff id="1"><Measure len="1/1">'
        f"<voice>{a}{b}</voice>"
        "</Measure></Staff></Score></museScore>"
    )
    path = _minimal_mscz(tmp_path, mscx)
    apply_partituur_mscz_conventions(path)
    with zipfile.ZipFile(path) as zf:
        out = zf.read("t.mscx").decode("utf-8")
    assert out.count("<Chord>") == 2
    assert 'type="Slur"' in out


def test_collapse_does_not_merge_untied_same_pitch(tmp_path: Path):
    """Zelfde toon zonder Tie (aparte lettergrepen) niet samentrekken."""
    from vsa.mscz_partituur import apply_partituur_mscz_conventions

    q = (
        "<Chord><durationType>quarter</durationType>"
        "<Note><pitch>62</pitch><tpc>10</tpc></Note></Chord>"
    )
    mscx = (
        '<?xml version="1.0"?>'
        "<museScore><Score><Style></Style>"
        '<Staff id="1"><Measure len="3/4">'
        f"<voice>{q}{q}{q}</voice>"
        "</Measure></Staff></Score></museScore>"
    )
    path = _minimal_mscz(tmp_path, mscx)
    apply_partituur_mscz_conventions(path)
    with zipfile.ZipFile(path) as zf:
        out = zf.read("t.mscx").decode("utf-8")
    assert out.count("<Chord>") == 3


def test_tempo_words_stay_visible_and_follow_tempo() -> None:
    """Metronoom onzichtbaar; tempo-woord zichtbaar op het geldende tempo."""
    from vsa.mscz_partituur import _hide_tempo_marks

    mscx = (
        "<Tempo><tempo>1.2</tempo><followText>1</followText></Tempo>\n<Chord/>\n"
        "<Tempo><visible>0</visible><tempo>2</tempo><text>a tempo</text></Tempo>"
    )
    out = _hide_tempo_marks(mscx)
    metronome, word = out.split("<Chord/>")
    assert "<visible>0</visible>" in metronome
    assert "<visible>" not in word
    assert "<tempo>1.2</tempo>" in word


def test_repeat_count_is_printed_above_upper_staff() -> None:
    from vsa.mscz_partituur import _label_repeat_counts

    measure = "<Measure><endRepeat>3</endRepeat><voice></voice></Measure>"
    mscx = f'<Staff id="1">{measure}</Staff><Staff id="2">{measure}</Staff>'
    out = _label_repeat_counts(mscx)
    assert out.count("3\u00d7") == 1
    assert out.index("3\u00d7") < out.index('<Staff id="2">')


def test_header_replaces_imported_blocks() -> None:
    from vsa.mscz_partituur import _set_header

    mscx = (
        '<Staff id="1"><VBox><Text><eid>a</eid><style>title</style>'
        "<text>Onder</text></Text><Text><eid>b</eid><style>poet</style>"
        "<text>Dichter</text></Text></VBox><Measure/></Staff>"
    )
    out = _set_header(
        mscx, {"title": "Titel", "subtitle": "Onder", "lyricist": "Dichter"}
    )
    assert out.count("Onder") == 1 and out.count("Dichter") == 1
    assert "<style>subtitle</style>" in out and "<style>poet</style>" not in out


def test_klank_koor_gives_choir_sound() -> None:
    from vsa.mvsa_import import _is_choir
    from vsa.mvsa_musicxml import export_mvsa_to_musicxml
    from vsa.mvsa_validate import validate_mvsa_text

    body = "@do F4\nL: a_ ||\nS: do_ ||\nB: do_ ||\n"
    assert "voice.female" not in export_mvsa_to_musicxml(body)
    choir = export_mvsa_to_musicxml("@klank koor\n" + body)
    assert "voice.female" in choir and "voice.male" in choir
    assert _is_choir(choir)
    codes = [d.code for d in validate_mvsa_text("@klank orgel\n" + body)]
    assert "MVSA-KLANK" in codes
