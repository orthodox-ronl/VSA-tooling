"""Opbouw van de ``mvsa``-parser.

Verplaatst uit ``vsa.cli`` (migratieplan stap 10); ``cli`` importeert de namen opnieuw.
"""

from __future__ import annotations

import argparse

from .cli_audio import _add_mvsa_audio_format_parsers
from .cli_opties import (
    _add_lyrics_lang_arg,
    _add_partituur_style_args,
    _add_translit_args,
)


def _build_mvsa_parser() -> argparse.ArgumentParser:
    """Standalone top-level ``mvsa`` parser (not nested under ``vsa``)."""
    parser = argparse.ArgumentParser(
        prog="mvsa",
        description=(
            "mvsa draft: valideren, normaliseren, MusicXML of MSCZ. "
            "Draft-tooling voor meerstemmige .mvsa-bestanden "
            "(L + SATB). Zie docs/specification-mvsa/."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "subcommando's:\n"
            "  validate PATH\n"
            "      Valideer .mvsa (bestand of map).\n"
            "  mxl PATH [-o OUTPUT] [--section SECTION]\n"
            "      Exporteer naar SATB MusicXML (.mxl/.musicxml).\n"
            "  score-ir PATH [-o OUTPUT] [--section SECTION]\n"
            "      Exporteer naar Score-IR JSON (partituur; koormap/CoriB).\n"
            "  mscz PATH [-o OUTPUT] [--section SECTION]\n"
            "      Exporteer naar MuseScore (.mscz) via .mxl.\n"
            "  pdf PATH [-o OUTPUT] [--section SECTION]\n"
            "      Exporteer naar print-PDF via MuseScore.\n"
            "  svg PATH [-o OUTPUT] [--section SECTION]\n"
            "      Exporteer naar muziek-only SVG (koormap; MuseScore-brug).\n"
            "  mp3|ogg|wav PATH [-o OUTPUT]\n"
            "      Exporteer naar preview-audio (.mp3 / .ogg / .wav) via MuseScore.\n"
            "  normalize PATH [-o OUTPUT] [--pitch {preserve,doremi,a-g,vsa,ag-vsa}]\n"
            "      Canoniseer .mvsa (default: behoud noteernamen; optioneel herschrijf).\n"
            "  transpose PATH --to TONIC [-o OUTPUT] [--pitch {doremi,a-g,vsa,ag-vsa}]\n"
            "      Transponeer naar opgegeven tonica (@do); @mode blijft gelijk.\n"
            "  kuiser PATH [PATH…] [-o OUTPUT] [--check] [--pitch …]\n"
            "      Authoring-kuiser: strepen syncen, woordstreep-spatie, align "
            "(+ optioneel pitch).\n"
            "  syllabify PATH [--dry-run] [--extension EXT] [--unsyllabify]\n"
            "      Soft ``-`` in L-recite/cadens (Pyphen + dictionary; sync-veilig).\n"
            "\n"
            "voorbeelden:\n"
            "  mvsa validate examples\\mvsa\n"
            "  mvsa mxl lied.mvsa -o out.mxl --section schets1\n"
            "  mvsa mscz lied.mvsa -o out.mscz\n"
            "  mvsa mp3 lied.mvsa -o out.mp3\n"
            "  mvsa ogg lied.mvsa\n"
            "  mvsa normalize lied.mvsa -o out.mvsa\n"
            "  mvsa normalize lied.mvsa -o out.mvsa --pitch a-g\n"
            "  mvsa transpose lied.mvsa --to F4 -o out.mvsa\n"
            "  mvsa kuiser lied.mvsa\n"
            "  mvsa kuiser examples\\mvsa --check\n"
            "  mvsa syllabify examples\\mvsa\\syllabificatie-recite-mini.mvsa\n"
            "\n"
            "Andere bronnen: mxl … / mscz …\n"
            "Score → .mvsa: mxl mvsa … / mscz mvsa …\n"
            "\n"
            "Hulp: mvsa validate -h | mvsa mxl -h | "
            "mvsa mscz -h | mvsa pdf -h | mvsa svg -h | "
            "mvsa mp3 -h | "
            "mvsa ogg -h | mvsa wav -h | "
            "mvsa score-ir -h | "
            "mvsa normalize -h | "
            "mvsa transpose -h | mvsa kuiser -h | mvsa syllabify -h"
        ),
    )
    mvsa_sub = parser.add_subparsers(
        dest="mvsa_command",
        required=True,
        metavar="{validate,mxl,mscz,pdf,svg,mp3,ogg,wav,score-ir,normalize,transpose,kuiser,syllabify,text,vsa,import,products}",
    )
    m_validate = mvsa_sub.add_parser(
        "validate",
        help="Valideer .mvsa (structuur + sync-telling; draft-spec).",
        description=(
            "Controleer .mvsa-bestanden op structuur, maatstrepen en "
            "sync-telling L tegen stemmen (draft-spec docs/specification-mvsa/). "
            "Ook L-lyrics tegen de canonieke syllable-dictionary "
            "(warning; zie docs/formats/syllabificatie.md)."
        ),
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    m_validate.add_argument(
        "path",
        help=".mvsa-bestand of map met .mvsa-bestanden.",
    )
    m_validate.add_argument(
        "--require-zoektekst",
        action="store_true",
        help=(
            "Eis genormaliseerde YAML-zoektekst gelijk aan body "
            "(catalogusbronnen; zie docs/formats/zoektekst.md)."
        ),
    )
    m_validate.add_argument(
        "--config",
        default=None,
        help="Pad naar vsa.toml (o.a. [syllabificatie] dictionary).",
    )
    m_validate.add_argument(
        "--syllable-dictionary",
        metavar="PAD",
        default=None,
        help=(
            "Pad naar canonieke syllable_dictionary.nl.txt of .ksl.txt "
            "(overschrijft auto-detect / vsa.toml)."
        ),
    )
    _add_lyrics_lang_arg(m_validate)
    m_musicxml = mvsa_sub.add_parser(
        "mxl",
        aliases=["musicxml"],
        help="Exporteer .mvsa naar Coria-playback MusicXML.",
        description=(
            "Schrijf een Coria-playback-.mxl uit .mvsa (straat-puur). "
            "Zelfde vorm als vsa mxl / mscz mxl: PATH [-o OUTPUT]. "
            "Voor .mscz: mscz mxl. Voor bestaande .mxl: mxl normalize. "
            "Alias: musicxml (verouderd)."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "voorbeelden:\n"
            "  mvsa mxl examples\\mvsa\\kleine-intocht-zondag-hemelum.mvsa\n"
            "  mvsa mxl lied.mvsa -o generated\\lied.mxl\n"
            "  mvsa mxl lied.mvsa --section schets-a-bladcijfer -o out.mxl"
        ),
    )
    m_musicxml.add_argument(
        "path",
        help=".mvsa-bestand of map met .mvsa-bestanden (recursief).",
    )
    m_musicxml.add_argument(
        "-o",
        "--output",
        metavar="OUTPUT",
        default=None,
        help=(
            "Uitvoer-.mxl (default: sibling per bron). "
            "Alleen bij precies één bronbestand."
        ),
    )
    m_musicxml.add_argument(
        "--section",
        metavar="SECTION",
        default=None,
        help=(
            "Deze @sectie-id (niet @blok; default: hele bestand)."
        ),
    )
    m_musicxml.add_argument(
        "--bibliotheek-id",
        metavar="ID",
        default=None,
        dest="bibliotheek_id",
        help=(
            "Bibliotheek-id in MusicXML identification/rights "
            "(default: pad-sniff onder content-source/bibliotheek)."
        ),
    )
    _add_translit_args(m_musicxml, with_as_parts=True)
    from .canonicity_gate import add_allow_noncanonical_arg as _add_c3_mmxl

    _add_c3_mmxl(m_musicxml)
    m_mscz = mvsa_sub.add_parser(
        "mscz",
        help="Exporteer .mvsa naar MuseScore (.mscz) via MusicXML.",
        description=(
            "Keten: .mvsa -> .mxl -> MuseScore CLI -> .mscz. "
            "Vereist MuseScore 4 (of 3) op PATH of standaard Windows-pad. "
            "Zie docs/plans/mvsa-conversions.md."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "voorbeelden:\n"
            "  mvsa mscz examples\\mvsa\\alleluia-toon-8.canonieke.mvsa\n"
            "  mvsa mscz lied.mvsa -o generated\\lied.mscz "
            "--section schets2-oct-doremi\n"
            "  mvsa mscz lied.mvsa -o out.mscz --layout partituur "
            "--bibliotheek-id zangstuk/var/uv\n"
            "  mvsa mscz lied.mvsa -o out.mscz --keep-mxl generated\\lied.mxl"
        ),
    )
    m_mscz.add_argument(
        "path",
        help=".mvsa-bestand of map met .mvsa-bestanden (recursief).",
    )
    m_mscz.add_argument(
        "-o",
        "--output",
        metavar="OUTPUT",
        default=None,
        help=(
            "Uitvoer-.mscz (default: sibling naast elke bron, bijv. "
            "lied.mvsa.mscz). Alleen bij precies één bronbestand."
        ),
    )
    m_mscz.add_argument(
        "--section",
        metavar="SECTION",
        default=None,
        help=(
            "Alleen deze @sectie-id exporteren (niet @blok; "
            "default: hele bestand)."
        ),
    )
    m_mscz.add_argument(
        "--musescore",
        metavar="PATH",
        default=None,
        help="Pad naar MuseScore-executable (default: auto-detectie).",
    )
    m_mscz.add_argument(
        "--keep-mxl",
        metavar="PATH",
        default=None,
        help="Bewaar ook het tussenliggende .mxl op dit pad.",
    )
    m_mscz.add_argument(
        "--layout",
        metavar="PROFILE",
        default=None,
        help=(
            "MSCZ-layoutprofiel: partituur (default; A4/leesbaarheid/colofon), "
            "muziek (zelfde zonder titel/colofon; koormap-SVG), of plain "
            "(geen nabewerking). Zie docs/formats/mscz-leesbaarheid.md."
        ),
    )
    m_mscz.add_argument(
        "--bibliotheek-id",
        metavar="ID",
        default=None,
        dest="bibliotheek_id",
        help=(
            "Expliciete bibliotheek-id voor colofon (profiel partituur). "
            "Zonder deze optie: optionele pad-afleiding. Consumer bepaalt de id."
        ),
    )
    _add_translit_args(m_mscz)
    _add_partituur_style_args(m_mscz)
    from .canonicity_gate import add_allow_noncanonical_arg as _add_c3_mmscz

    _add_c3_mmscz(m_mscz)
    m_pdf = mvsa_sub.add_parser(
        "pdf",
        help="Exporteer .mvsa naar print-PDF voor zangers.",
        description=(
            "Partituur-PDF via MuseScore. Keten: .mvsa -> .mscz -> .pdf. "
            "Vereist MuseScore 4 (of 3). Bron .mscz: gebruik mscz pdf."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "voorbeelden:\n"
            "  mvsa pdf examples\\mvsa\\alleluia-toon-1.mvsa\n"
            "  mvsa pdf lied.mvsa -o generated\\lied.pdf --keep-mscz generated\\lied.mscz\n"
            "  mvsa pdf lied.mvsa --layout partituur --bibliotheek-id zangstuk/var/uv\n"
            "  mscz pdf lied.mscz -o lied.pdf"
        ),
    )
    m_pdf.add_argument(
        "path",
        help=".mvsa-bestand of map met .mvsa-bestanden (recursief).",
    )
    m_pdf.add_argument(
        "-o",
        "--output",
        metavar="OUTPUT",
        default=None,
        help=(
            "Uitvoer-.pdf (default: sibling per bron). "
            "Alleen bij precies één bronbestand."
        ),
    )
    m_pdf.add_argument(
        "--section",
        metavar="SECTION",
        default=None,
        help=(
            "Alleen bij .mvsa: deze @sectie-id (niet @blok; "
            "default: hele bestand)."
        ),
    )
    m_pdf.add_argument(
        "--musescore",
        metavar="PATH",
        default=None,
        help="Pad naar MuseScore-executable (default: auto-detectie).",
    )
    m_pdf.add_argument(
        "--keep-mscz",
        metavar="PATH",
        default=None,
        help="Bij .mvsa: bewaar ook het tussenliggende .mscz op dit pad.",
    )
    m_pdf.add_argument(
        "--keep-mxl",
        metavar="PATH",
        default=None,
        help="Bij .mvsa: bewaar ook het tussenliggende partituur-.mxl.",
    )
    m_pdf.add_argument(
        "--layout",
        metavar="PROFILE",
        default=None,
        help=(
            "Bij .mvsa: MSCZ-layoutprofiel partituur (default) of plain "
            "(zie mvsa mscz --layout)."
        ),
    )
    m_pdf.add_argument(
        "--bibliotheek-id",
        metavar="ID",
        default=None,
        dest="bibliotheek_id",
        help="Bij .mvsa + layout partituur: expliciete bibliotheek-id voor colofon.",
    )
    _add_translit_args(m_pdf)
    _add_partituur_style_args(m_pdf)
    from .canonicity_gate import add_allow_noncanonical_arg as _add_c4_mpdf

    _add_c4_mpdf(m_pdf)
    m_svg = mvsa_sub.add_parser(
        "svg",
        help="Exporteer .mvsa naar partituur-SVG (koormap).",
        description=(
            "Bron .mvsa: kale muziek-SVG. Default --engine musescore "
            "(geen titel/colofon; layout muziek; viewBox-trim; MuseScore 4). "
            "--engine eigen: Score-IR → eigen muziekrenderer (drie beelden: "
            "notes / vsa-notes / vsa; geen MuseScore). "
            "Bron .mscz: gebruik mscz svg."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "voorbeelden:\n"
            "  mvsa svg examples\\mvsa\\1a-vredeslitanie.mvsa\n"
            "  mvsa svg lied.mvsa -o generated\\lied.mvsa.svg\n"
            "  mvsa svg lied.mvsa --lyrics-font-size 14 --cue-font-size 11\n"
            "  mvsa svg lied.mvsa --engine eigen --view vsa-notes\n"
            "  mscz svg generated\\lied.mscz -o generated\\lied.svg\n"
            "  mvsa svg lied.mvsa --section schets1 --keep-mscz generated\\lied.mscz"
        ),
    )
    m_svg.add_argument(
        "path",
        help=".mvsa-bestand of map met .mvsa-bestanden (recursief).",
    )
    m_svg.add_argument(
        "-o",
        "--output",
        metavar="OUTPUT",
        default=None,
        help=(
            "Uitvoer-.svg (default: sibling per bron). "
            "Alleen bij precies één bronbestand."
        ),
    )
    m_svg.add_argument(
        "--section",
        metavar="SECTION",
        default=None,
        help=(
            "Alleen bij .mvsa: deze @sectie-id (niet @blok; "
            "default: hele bestand)."
        ),
    )
    m_svg.add_argument(
        "--musescore",
        metavar="PATH",
        default=None,
        help="Pad naar MuseScore-executable (default: auto-detectie).",
    )
    m_svg.add_argument(
        "--keep-mscz",
        metavar="PATH",
        default=None,
        help="Bij .mvsa: bewaar ook het tussenliggende .mscz (layout muziek).",
    )
    m_svg.add_argument(
        "--keep-mxl",
        metavar="PATH",
        default=None,
        help="Bij .mvsa: bewaar ook het tussenliggende partituur-.mxl.",
    )
    m_svg.add_argument(
        "--bibliotheek-id",
        metavar="ID",
        default=None,
        dest="bibliotheek_id",
        help="Alleen bij .mvsa; genegeerd voor layout muziek (geen colofon).",
    )
    _add_translit_args(m_svg)
    m_svg.add_argument(
        "--no-trim",
        action="store_true",
        help="Laat MuseScore-A4-SVG ongewijzigd (geen viewBox-trim).",
    )
    m_svg.add_argument(
        "--transparent",
        action="store_true",
        help=(
            "Geen witte achtergrond na trim (transparant). "
            "Default: witte rechthoek achter de notatie. "
            "Alleen bij --engine musescore."
        ),
    )
    m_svg.add_argument(
        "--engine",
        metavar="NAME",
        choices=["musescore", "eigen"],
        default="musescore",
        help=(
            "SVG-engine: musescore (default; print/fallback) of eigen "
            "(Score-IR → eigen muziekrenderer, zonder MuseScore)."
        ),
    )
    m_svg.add_argument(
        "--view",
        metavar="NAME",
        choices=["notes", "vsa-notes", "vsa"],
        default=None,
        help=(
            "Alleen bij --engine eigen. notes (default): partituur zonder "
            "VSA-strepen. vsa-notes: dezelfde partituur mét sopraan-VSA. "
            "vsa: kale VSA, zonder notenbalk."
        ),
    )
    m_svg.add_argument(
        "--system-width",
        metavar="PX",
        default=None,
        dest="system_width",
        help=(
            "Alleen bij --engine eigen. Regelbreedte in tekening-eenheden "
            "(default 1270). Een langere regel breekt af. 'none' breekt alleen "
            "op @nieuw-systeem."
        ),
    )
    m_svg.add_argument(
        "--systemen",
        metavar="N",
        type=int,
        default=None,
        help=(
            "Alleen bij --engine eigen. Zoek de regelbreedte waarbij het stuk "
            "N systemen (notenbalkregels) krijgt; minder systemen = dichter, "
            "meer = ruimer. Gaat vóór --system-width."
        ),
    )
    _add_partituur_style_args(m_svg)
    from .canonicity_gate import add_allow_noncanonical_arg as _add_c3_msvg

    _add_c3_msvg(m_svg)
    _add_mvsa_audio_format_parsers(mvsa_sub)
    m_normalize = mvsa_sub.add_parser(
        "normalize",
        help="Normaliseer .mvsa (uitlijning; optioneel herschrijf hoogten).",
        description=(
            "Canoniseer een .mvsa-bestand. Default --pitch preserve: "
            "noteernamen op S/A/T/B blijven zoals in de bron; alleen "
            "kolomuitlijning. Met --pitch doremi|a-g|vsa|ag-vsa herschrijf je "
            "hoogten (abc blijft alias van a-g). "
            "(Score → .mvsa via mxl/mscz mvsa gebruikt ag-vsa als default.) "
            "Zie docs/plans/mvsa-conversions.md."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "voorbeelden:\n"
            "  mvsa normalize examples\\mvsa\\alleluia-toon-8.mvsa "
            "-o generated\\alleluia.normalized.mvsa\n"
            "  mvsa normalize examples\\mvsa\\alleluia-toon-8.mvsa "
            "--pitch a-g -o generated\\alleluia.ag.mvsa\n"
            "  mvsa normalize lied.mvsa --pitch doremi --octave-style @oct"
        ),
    )
    m_normalize.add_argument(
        "path",
        help=".mvsa-bestand of map met .mvsa-bestanden (recursief).",
    )
    m_normalize.add_argument(
        "-o",
        "--output",
        metavar="OUTPUT",
        default=None,
        help=(
            "Uitvoerbestand (default: <stem>.normalized.mvsa per bron). "
            "Alleen bij precies één bronbestand."
        ),
    )
    m_normalize.add_argument(
        "--pitch",
        choices=["preserve", "doremi", "a-g", "abc", "vsa", "ag-vsa"],
        default=None,
        help=(
            "Doel-spelling op stemregels. Default bij .mvsa-bron: preserve. "
            "doremi = laddergraden t.o.v. @do/@oct; "
            "a-g (alias abc) = toonnamen (octaaf via --octave-style); "
            "vsa = eerste toon doremi + EHM; "
            "ag-vsa = per systeem eerste a–g + EHM + eindanker."
        ),
    )
    m_normalize.add_argument(
        "--octave-style",
        choices=["@oct", "marker", "none"],
        default="@oct",
        help=(
            "Octaafschrijfwijze voor a–g/ag-vsa: "
            "@oct = relatief (Bb, c+; default); "
            "none = absoluut (Bb4; niet met --pitch doremi); "
            "marker = nog niet geïmplementeerd."
        ),
    )
    m_normalize.add_argument(
        "--no-align",
        action="store_true",
        help="Sla canonieke kolomuitlijning over.",
    )
    m_normalize.add_argument(
        "--dry-run",
        action="store_true",
        help=(
            "Schrijf niets; noem doelbestanden die anders zouden worden "
            "weggeschreven."
        ),
    )
    m_normalize.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Met --dry-run: toon ook een begrensde unified diff per bestand.",
    )
    m_transpose = mvsa_sub.add_parser(
        "transpose",
        help="Transponeer .mvsa naar een opgegeven tonica (@do).",
        description=(
            "Verschuif alle @do-regels en klinkende stemtonen naar --to "
            "(zelfde vorm als @do: F4, Bb3, of F zonder octaafcijfer). "
            "@mode blijft gelijk (majeur blijft majeur). "
            "Default --pitch ag-vsa. Uitvoer: sibling "
            "<stem>.transposed.mvsa (of -o bij één bron)."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "voorbeelden:\n"
            "  mvsa transpose "
            "examples\\bug-cases\\alleluia-9b-toon-3-vokn.mvsa --to F4\n"
            "  mvsa transpose lied.mvsa --to F -o generated\\lied.in-F.mvsa\n"
            "  mvsa transpose examples\\bug-cases --to F4"
        ),
    )
    m_transpose.add_argument(
        "path",
        help=".mvsa-bestand of map met .mvsa-bestanden (recursief).",
    )
    m_transpose.add_argument(
        "--to",
        required=True,
        metavar="TONIC",
        help="Doeltonica, bv. F4 of F (octaaf van bron-@do).",
    )
    m_transpose.add_argument(
        "-o",
        "--output",
        metavar="OUTPUT",
        default=None,
        help=(
            "Uitvoerbestand (default: <stem>.transposed.mvsa per bron). "
            "Alleen bij precies één bronbestand."
        ),
    )
    m_transpose.add_argument(
        "--pitch",
        choices=["doremi", "a-g", "abc", "vsa", "ag-vsa"],
        default="ag-vsa",
        help=(
            "Spelling na transpositie (default: ag-vsa). "
            "doremi / a-g / vsa / ag-vsa; a–g-octaaf via --octave-style."
        ),
    )
    m_transpose.add_argument(
        "--octave-style",
        choices=["@oct", "marker", "none"],
        default="@oct",
        help=(
            "Octaafschrijfwijze voor a–g/ag-vsa: "
            "@oct = relatief (default); none = absoluut (niet met doremi); "
            "marker = nog niet klaar."
        ),
    )
    m_transpose.add_argument(
        "--no-align",
        action="store_true",
        help="Sla canonieke kolomuitlijning over.",
    )
    m_transpose.add_argument(
        "--dry-run",
        action="store_true",
        help=(
            "Schrijf niets; noem doelbestanden die anders zouden worden "
            "weggeschreven."
        ),
    )
    m_transpose.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Met --dry-run: toon ook een begrensde unified diff per bestand.",
    )
    m_score_ir = mvsa_sub.add_parser(
        "score-ir",
        aliases=["ir"],
        help="Exporteer .mvsa naar Score-IR JSON (partituur-profiel).",
        description=(
            "Schrijf Score-IR (format score-ir, profile partituur): "
            "maatgerichte JSON met SA/TB-voices, lyrics en @tekst-cues. "
            "Contract: docs/plans/partituur-ir.md. Alias: ir."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "voorbeelden:\n"
            "  mvsa score-ir examples\\mvsa\\1a-vredeslitanie.mvsa\n"
            "  mvsa score-ir lied.mvsa -o generated\\lied.score-ir.json\n"
            "  mvsa ir lied.mvsa --section schets1 -o out.json\n"
            "  mvsa score-ir lied.mvsa --musicxml\n"
            "  mvsa score-ir lied.mvsa --musicxml generated\\lied.from-ir.musicxml\n"
            "  mvsa score-ir examples\\mvsa --musicxml"
        ),
    )
    m_score_ir.add_argument(
        "path",
        help=".mvsa-bestand of map met .mvsa-bestanden (recursief).",
    )
    m_score_ir.add_argument(
        "-o",
        "--output",
        metavar="OUTPUT",
        default=None,
        help=(
            "Uitvoerbestand (.json). Default: sibling "
            "lied.mvsa.score-ir.json."
        ),
    )
    m_score_ir.add_argument(
        "--section",
        metavar="SECTION",
        default=None,
        help="Alleen deze @sectie-id exporteren (niet @blok).",
    )
    m_score_ir.add_argument(
        "--bibliotheek-id",
        metavar="ID",
        default=None,
        help="Optionele bibliotheek-id in meta.bibliotheekId.",
    )
    m_score_ir.add_argument(
        "--musicxml",
        nargs="?",
        const="",
        default=None,
        metavar="PATH",
        help=(
            "Schrijf ook partituur-MusicXML uit Score-IR (from-ir). "
            "Zonder PATH: sibling lied.mvsa.from-ir.musicxml (ook bij "
            "map). Met PATH: alleen bij precies één bron."
        ),
    )
    m_score_ir.add_argument(
        "--translit",
        action="store_true",
        help=(
            "Neem de transliteratie (ander schrift) op als tweede tekstlaag "
            "(lyric number=2) in Score-IR en from-ir."
        ),
    )
    from .canonicity_gate import add_allow_noncanonical_arg as _add_c4_msir

    _add_c4_msir(m_score_ir)
    m_kuiser = mvsa_sub.add_parser(
        "kuiser",
        help="Kuiser: canonieke authoring-vorm (Q1–Q8 actief; Q9=--check).",
        description=(
            "Pas kuiser toe op .mvsa (contract docs/formats/kuiser.md Q1–Q9). "
            "Actief: Q6 banners (tenzij --werkbank), Q2/Q3, repair, Q4/Q5, "
            "Q8 normalize/align, Q1 YAML-FM/zoektekst, Q7 validate-gate. "
            "Default: schrijf in-place. --dry-run = preview; "
            "--check = geen schrijven + exit 1 bij wijziging. "
            "Optioneel --pitch zoals bij normalize."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "voorbeelden:\n"
            "  mvsa kuiser examples\\mvsa\\alleluia-toon-8.mvsa\n"
            "  mvsa kuiser examples\\mvsa --dry-run\n"
            "  mvsa kuiser examples\\mvsa --check\n"
            "  mvsa kuiser lied.mvsa -o generated\\lied.kuiser.mvsa\n"
            "  mvsa kuiser lied.mvsa --pitch a-g"
        ),
    )
    m_kuiser.add_argument(
        "paths",
        nargs="+",
        help=".mvsa-bestand(en) of map(pen) met .mvsa-bestanden.",
    )
    m_kuiser.add_argument(
        "-o",
        "--output",
        metavar="OUTPUT",
        default=None,
        help=(
            "Uitvoerbestand (alleen bij één bronbestand). "
            "Default: schrijf in-place."
        ),
    )
    m_kuiser.add_argument(
        "--check",
        action="store_true",
        help=(
            "Geen schrijven; exit 1 als er iets zou wijzigen "
            "(strikte controle)."
        ),
    )
    m_kuiser.add_argument(
        "--dry-run",
        action="store_true",
        help=(
            "Schrijf niets; noem doelbestanden die anders zouden worden "
            "weggeschreven."
        ),
    )
    m_kuiser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Met --dry-run: toon ook een begrensde unified diff per bestand.",
    )
    m_kuiser.add_argument(
        "--pitch",
        choices=["preserve", "doremi", "a-g", "abc", "vsa", "ag-vsa"],
        default="preserve",
        help=(
            "Doel-spelling (default: preserve). Zelfde als normalize: "
            "doremi / a-g / vsa / ag-vsa."
        ),
    )
    m_kuiser.add_argument(
        "--octave-style",
        choices=["@oct", "marker", "none"],
        default="@oct",
        help=(
            "Octaafschrijfwijze voor a–g/ag-vsa: "
            "@oct = relatief (default); none = absoluut (niet met doremi)."
        ),
    )
    m_kuiser.add_argument(
        "--no-align",
        action="store_true",
        help="Sla canonieke kolomuitlijning over.",
    )
    m_kuiser.add_argument(
        "--werkbank",
        action="store_true",
        help=(
            "Behoud import-/schetsbanners (# Imported:, WAARSCHUWING-box). "
            "Default (catalogus): strip die banners (Q6)."
        ),
    )
    m_syllabify = mvsa_sub.add_parser(
        "syllabify",
        help=(
            "Zet of verwijder lettergreepstreepjes in .mvsa L-tekst "
            "(recite + cadens; sync-veilig)."
        ),
        description=(
            "Schrijfhulp: soft ``-`` in L-recite ``(…)`` en uitbreiding van "
            "ongesplitste cadens-woorden naar hyphen-ketens, met ``-``-holds "
            "op stemmen zodat sync klopt. Zelfde Pyphen/dictionary als "
            "``vsa syllabify``. Norm: docs/formats/syllabificatie.md."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "voorbeelden:\n"
            "  mvsa syllabify examples\\mvsa\\syllabificatie-recite-mini.mvsa\n"
            "  mvsa syllabify lied.mvsa --dry-run\n"
            "  mvsa syllabify lied.mvsa --extension .syl.mvsa\n"
            "  mvsa syllabify lied.mvsa --unsyllabify --dry-run"
        ),
    )
    m_syllabify.add_argument(
        "path",
        help=".mvsa-bestand of map (recursief alle .mvsa).",
    )
    m_syllabify.add_argument(
        "--dry-run",
        action="store_true",
        help="Toon resultaat zonder bestanden te schrijven (default: schrijf in-place).",
    )
    m_syllabify.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Per bestand een statusregel; zonder -v alleen een eindsummary.",
    )
    m_syllabify.add_argument(
        "--in-place",
        action="store_true",
        help=(
            "Schrijf terug naar elk bronbestand (default-gedrag; "
            "flag blijft voor expliciete scripts)."
        ),
    )
    m_syllabify.add_argument(
        "--extension",
        metavar="EXT",
        default=None,
        help=(
            "Schrijf naast het bronbestand met deze extensie "
            "(bijv. .syl.mvsa) i.p.v. in-place."
        ),
    )
    m_syllabify.add_argument(
        "--unsyllabify",
        action="store_true",
        help=(
            "Verwijder soft ``-`` binnen recite ``(…)``. "
            "Cadens-ketens worden niet samengevoegd."
        ),
    )
    m_syllabify.add_argument(
        "--no-align",
        action="store_true",
        help="Sla kolomuitlijning na herschrijven over.",
    )
    m_syllabify.add_argument(
        "--config",
        default=None,
        help="Pad naar vsa.toml (o.a. [syllabificatie] dictionary).",
    )
    m_syllabify.add_argument(
        "--syllable-dictionary",
        metavar="PAD",
        default=None,
        help=(
            "Pad naar canonieke syllable_dictionary.nl.txt of .ksl.txt "
            "(overschrijft auto-detect / vsa.toml)."
        ),
    )
    _add_lyrics_lang_arg(m_syllabify)
    m_text = mvsa_sub.add_parser(
        "text",
        help="Platte gezongen tekst → sibling .lyrics.txt (product lyrics).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "voorbeelden:\n"
            "  mvsa text lied.mvsa\n"
            "  mvsa text lied.mvsa -o generated\\lied.lyrics.txt"
        ),
    )
    m_text.add_argument(
        "path",
        help=".mvsa-bestand of map met .mvsa-bestanden (recursief).",
    )
    m_text.add_argument(
        "-o",
        "--output",
        default=None,
        help=(
            "Uitvoer (default: sibling <bronnaam>.lyrics.txt). "
            "Alleen bij precies één bronbestand."
        ),
    )
    from .canonicity_gate import add_allow_noncanonical_arg as _add_c3_mvsa_text

    _add_c3_mvsa_text(m_text)
    m_vsa = mvsa_sub.add_parser(
        "vsa",
        help="Extraheer eenstemmige .mvsa.vsa uit .mvsa (E1–E6).",
        description=(
            "Zet een .mvsa om naar een eenstemmige .vsa (product). "
            "Zonder --voice of met één --voice x → sibling "
            "<bronnaam>.vsa (default-stem S). "
            "--voice all → per stem <bronnaam>.{stem}.vsa (lowercase). "
            "Elke MVSA-maat wordt één VSA-strofe (*). "
            "Contract: docs/formats/mvsa-vsa-contract.md (E1–E6)."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "voorbeelden:\n"
            "  mvsa vsa lied.mvsa\n"
            "  mvsa vsa lied.mvsa --voice t\n"
            "  mvsa vsa lied.mvsa --voice all\n"
            "  mvsa vsa lied.mvsa -o generated\\lied.mvsa.vsa"
        ),
    )
    m_vsa.add_argument(
        "path",
        help=".mvsa-bestand of map met .mvsa-bestanden (recursief).",
    )
    m_vsa.add_argument(
        "-o",
        "--output",
        default=None,
        help=(
            "Uitvoerbestand (default: sibling <bronnaam>.vsa). "
            "Alleen bij precies één bron én één uitvoerbestand "
            "(niet bij --voice all)."
        ),
    )
    from .canonicity_gate import add_allow_noncanonical_arg as _add_c3_mvsa_vsa

    _add_c3_mvsa_vsa(m_vsa)
    m_vsa.add_argument(
        "--voice",
        metavar="ID",
        default=None,
        help=(
            "Stem-id in de MVSA (default: @melodie uit het bestand, anders S). "
            "Eén stem → altijd "
            "sibling <bronnaam>.vsa. Met 'all': per stem "
            "<bronnaam>.{stem}.vsa (stem lowercase, ook .s.vsa)."
        ),
    )

    from .cli_import import add_mvsa_import_parser
    from .street_products import add_products_parser

    add_mvsa_import_parser(mvsa_sub)
    add_products_parser(mvsa_sub, street="mvsa", with_skip_svg=True)
    return parser
