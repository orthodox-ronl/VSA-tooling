"""Opbouw van de ``vsa``-parser.

Verplaatst uit ``vsa.cli`` (migratieplan stap 10); ``cli`` importeert de namen opnieuw.
"""

from __future__ import annotations

import argparse

from .cli_audio import _add_vsa_audio_format_parsers
from .cli_opties import _add_lyrics_lang_arg, _add_translit_args


def _build_parser():
    parser = argparse.ArgumentParser(prog="vsa")
    parser.add_argument("--config", help="Pad naar vsa.toml", default=None)
    parser.add_argument("--version", action="store_true", help="Toon versie")

    subparsers = parser.add_subparsers(dest="command")

    validate = subparsers.add_parser("validate")
    validate.add_argument("path")
    validate.add_argument("--config", default=None)
    validate.add_argument(
        "--syllable-dictionary",
        metavar="PAD",
        default=None,
        help=(
            "Pad naar canonieke syllable_dictionary.nl.txt of .ksl.txt "
            "(overschrijft auto-detect / vsa.toml)."
        ),
    )
    _add_lyrics_lang_arg(validate)
    validate.add_argument(
        "--summary",
        action="store_true",
        help="Compacte eenregelige foutmeldingen (zonder broncontext).",
    )

    parse = subparsers.add_parser("parse")
    parse.add_argument("path")
    parse.add_argument("--ast", action="store_true")

    blocks = subparsers.add_parser("blocks")
    blocks.add_argument("path")
    blocks.add_argument("--json", action="store_true")

    svg = subparsers.add_parser(
        "svg",
        help="Render .vsa naar muziek-only SVG (default: sibling .vsa.svg).",
        description=(
            "Render eenstemmige .vsa naar SVG (alleen notatie, geen titel). "
            "INPUT = één .vsa of map (recursief). Default-uitvoer: sibling "
            "<bronnaam>.vsa.svg naast elke bron (zelfde naamgeving als "
            "mvsa svg → .mvsa.svg). -o/--output alleen bij precies één bron."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Voorbeelden:\n"
            "  vsa svg examples\\minimal\\050_svg_demo.vsa\n"
            "  vsa svg lied.vsa -o generated\\lied.vsa.svg\n"
            "  vsa svg examples\\minimal --max-line-width 400\n"
            "  vsa svg lied.vsa --engine eigen\n"
            "  vsa svg lied.vsa --engine eigen --view vsa-notes"
        ),
    )
    svg.add_argument(
        "input",
        help=".vsa-bestand of map met .vsa-bestanden (recursief).",
    )
    svg.add_argument(
        "-o",
        "--output",
        metavar="OUTPUT",
        default=None,
        help=(
            "Uitvoer-.svg (default: sibling <naam>.vsa.svg per bron). "
            "Alleen bij precies één bronbestand."
        ),
    )
    svg.add_argument("--config", default=None)
    svg.add_argument("--max-line-width", type=float, default=None)
    from .canonicity_gate import add_allow_noncanonical_arg as _add_c3_arg

    _add_c3_arg(svg)
    _add_translit_args(svg)
    svg.add_argument(
        "--translit-alleen",
        action="store_true",
        dest="translit_alleen",
        help=(
            "Zet de transliteratie op de plaats van de brontekst (geen tweede "
            "regel). Vereist --translit-modus. Default: uit."
        ),
    )
    svg.add_argument(
        "--engine",
        metavar="NAME",
        choices=["vsa", "eigen"],
        default="vsa",
        help=(
            "vsa (default): VSA-notatie (sibling .vsa.svg). eigen: eenstemmige "
            "partituur met de eigen muziekrenderer, zonder MuseScore "
            "(sibling .vsa.eigen-notes.svg of .vsa.eigen-vsa-notes.svg)."
        ),
    )
    svg.add_argument(
        "--view",
        metavar="NAME",
        choices=["notes", "vsa-notes"],
        default=None,
        help=(
            "Alleen bij --engine eigen. notes (default): noten zonder "
            "VSA-strepen. vsa-notes: noten met VSA-strepen."
        ),
    )
    svg.add_argument(
        "--system-width",
        metavar="PX",
        default=None,
        dest="system_width",
        help=(
            "Alleen bij --engine eigen. Regelbreedte in tekening-eenheden "
            "(default 1270)."
        ),
    )
    svg.add_argument(
        "--bogen",
        metavar="KANT",
        choices=["standaard", "onder", "auto", "boven"],
        default=None,
        help=(
            "Alleen bij --engine eigen. standaard (default): melismaboog aan "
            "de kant van de noten, dus tegenover de stokken (stokken omhoog: "
            "boog onder; anders boven). onder: altijd onder; de tekst schuift "
            "zo nodig iets omlaag. auto: onder als daar ruimte is, anders "
            "boven. boven: altijd boven."
        ),
    )
    svg.add_argument(
        "--stokken",
        metavar="RICHTING",
        choices=["standaard", "omhoog"],
        default=None,
        help=(
            "Alleen bij --engine eigen. standaard (default): zoals gebruikelijk "
            "bij eenstemmige muziek; onder de middelste lijn omhoog, op of "
            "boven die lijn omlaag; een balkgroep volgt de noot die het verst "
            "van de middelste lijn ligt. omhoog: alle stokken omhoog."
        ),
    )
    svg.add_argument(
        "--balken",
        metavar="SOORT",
        choices=["lettergreep", "tel"],
        default=None,
        help=(
            "Alleen bij --engine eigen. lettergreep (default): zoals in "
            "traditionele zangmuziek; een balk verbindt alleen noten op één "
            "lettergreep (melisma), andere achtsten krijgen een vlaggetje. "
            "tel: balken per tel (modern)."
        ),
    )
    svg.add_argument(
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

    from .street_products import add_products_parser as _add_vsa_products_parser

    _add_vsa_products_parser(subparsers, street="vsa", with_skip_svg=True)

    vsa_score_ir = subparsers.add_parser(
        "score-ir",
        help="Score-IR (+ optioneel from-ir) uit .vsa.",
    )
    vsa_score_ir.add_argument("path", help=".vsa-bestand of map (recursief).")
    vsa_score_ir.add_argument("-o", "--output", default=None)
    vsa_score_ir.add_argument(
        "--musicxml",
        nargs="?",
        const="",
        default=None,
        metavar="PATH",
        help="Schrijf ook from-ir MusicXML (zonder PATH: sibling).",
    )
    vsa_score_ir.add_argument("--musescore", default=None)
    from .canonicity_gate import add_allow_noncanonical_arg as _add_c3_sir

    _add_c3_sir(vsa_score_ir)

    vsa_mscz = subparsers.add_parser(
        "mscz",
        help="Partituur-.mscz-sibling uit .vsa (meta-key mscz).",
    )
    vsa_mscz.add_argument("path", help=".vsa-bestand of map (recursief).")
    vsa_mscz.add_argument("-o", "--output", default=None)
    vsa_mscz.add_argument("--musescore", default=None)
    from .canonicity_gate import add_allow_noncanonical_arg as _add_c3_vmscz

    _add_c3_vmscz(vsa_mscz)

    process = subparsers.add_parser("process")
    process.add_argument("input")
    process.add_argument("output_dir")
    process.add_argument("--config", default=None)
    process.add_argument("--no-validate", action="store_true")
    process.add_argument("--max-line-width", type=float, default=None)

    build_markdown = subparsers.add_parser("build-markdown")
    build_markdown.add_argument("input_dir")
    build_markdown.add_argument("output_dir")
    build_markdown.add_argument("assets_dir")
    build_markdown.add_argument("--config", default=None)
    build_markdown.add_argument("--assets-url-prefix", default=None)
    build_markdown.add_argument("--max-line-width", type=float, default=None)
    build_markdown.add_argument(
        "--output-mode",
        choices=["img", "shortcode"],
        default=None,
    )

    from .kuiser_cli import add_kuiser_parser

    add_kuiser_parser(subparsers, street="vsa", implemented=True)

    format_cmd = subparsers.add_parser(
        "format",
        help=(
            "Strofe-layout in .vsa-body (* / / / newline; regels of flow; "
            "--dry-run toont resultaat)."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description=(
            "Herschrijf strofegrenzen en regelindeling in de VSA-body. "
            "YAML-frontmatter blijft onaangeroerd. Geen syllabify/zoektekst. "
            "--dry-run toont het resultaat zonder te schrijven; "
            "--check controleert alleen of er iets zou wijzigen. "
            "Contract: docs/formats/vsa-format.md."
        ),
        epilog=(
            "voorbeelden:\n"
            "  vsa format lied.vsa\n"
            "  vsa format communievers/kruisverheffing/hemelum --wrap 20\n"
            "  vsa format lied.vsa --boundary slash --layout flow\n"
            "  vsa format lied.vsa --wrap 40\n"
            "  vsa format lied.vsa --dry-run\n"
            "  vsa format examples\\minimal --check\n"
            "  vsa format lied.vsa -o generated\\lied.fmt.vsa"
        ),
    )
    format_cmd.add_argument(
        "paths",
        nargs="+",
        help=(
            ".vsa-bestand, map (recursief), of catalogus-id "
            "(zie docs/reference/cli/input-pad.md)."
        ),
    )
    format_cmd.add_argument(
        "-o",
        "--output",
        default=None,
        help="Uitvoerpad (alleen bij precies één bronbestand; default: in-place).",
    )
    format_cmd.add_argument(
        "--check",
        action="store_true",
        help=(
            "Geen schrijven; alleen rapporteren of er iets zou wijzigen "
            "(exit 1 bij wijziging). Niet combineren met --dry-run."
        ),
    )
    format_cmd.add_argument(
        "--dry-run",
        action="store_true",
        help=(
            "Toon het geformatteerde resultaat op het scherm; schrijf niets. "
            "Niet combineren met --check of -o."
        ),
    )
    format_cmd.add_argument(
        "--boundary",
        choices=["star", "slash", "newline"],
        default="star",
        help="Strofegrens in de bron (default: star = *).",
    )
    format_cmd.add_argument(
        "--layout",
        choices=["lines", "flow"],
        default="lines",
        help="lines = één strofe per regel; flow = doorlopend (niet met newline).",
    )
    format_cmd.add_argument(
        "--wrap",
        type=int,
        default=0,
        metavar="N",
        help=(
            "Soft-wrap per strofe op zichtbare-tekst-budget N "
            "(voortzetting: 4 spaties die meetellen; inhoud N-4). "
            "0 = uit; anders N ≥ 4. Zie docs/formats/vsa-format.md."
        ),
    )

    syllabify = subparsers.add_parser(
        "syllabify",
        help=(
            "Zet of verwijder lettergreepstreepjes in VSA-tekst "
            "(Pyphen nl_NL; ook brugstreepjes op scope-grenzen)."
        ),
    )
    syllabify.add_argument(
        "path",
        help=(
            "VSA-bestand (.vsa), map (recursief alle .vsa) of één "
            "Markdown-bestand (.md: alleen de ::: vsa-blokken, daarna validate)."
        ),
    )
    syllabify.add_argument(
        "--dry-run",
        action="store_true",
        help="Toon resultaat zonder bestanden te schrijven (default: schrijf in-place).",
    )
    syllabify.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Per bestand een statusregel; zonder -v alleen een eindsummary.",
    )
    syllabify.add_argument(
        "--in-place",
        action="store_true",
        help=(
            "Schrijf terug naar elk bronbestand (default-gedrag; "
            "flag blijft voor expliciete scripts)."
        ),
    )
    syllabify.add_argument(
        "--extension",
        metavar="EXT",
        default=None,
        help=(
            "Schrijf naast het bronbestand met deze extensie "
            "(bijv. .syl.vsa of syl.vsa: xyz.vsa wordt xyz.syl.vsa) "
            "i.p.v. in-place."
        ),
    )
    syllabify.add_argument(
        "--unsyllabify",
        action="store_true",
        help=(
            "Verwijder lettergreepstreepjes (ook brugstreepjes rond scopes; "
            "scope-inhoud en ELM-'-' blijven staan)."
        ),
    )
    syllabify.add_argument(
        "--config",
        default=None,
        help="Pad naar vsa.toml (o.a. [syllabificatie] dictionary).",
    )
    syllabify.add_argument(
        "--syllable-dictionary",
        metavar="PAD",
        default=None,
        help=(
            "Pad naar canonieke syllable_dictionary.nl.txt of .ksl.txt "
            "(overschrijft auto-detect / vsa.toml)."
        ),
    )
    _add_lyrics_lang_arg(syllabify)

    text_cmd = subparsers.add_parser(
        "text",
        help=(
            "Lyrics-product uit .vsa → sibling .lyrics.txt (meta lyrics)."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Alleen .vsa (straat-puur). Voor .mvsa: mvsa text; voor .mscz: "
            "mscz text.\n"
            "Default: sibling <bronnaam>.lyrics.txt + products-meta.\n"
            "\n"
            "voorbeelden:\n"
            "  vsa text lied.vsa\n"
            "  vsa text lied.vsa -o generated\\lied.lyrics.txt"
        ),
    )
    text_cmd.add_argument(
        "path",
        help=".vsa-bestand of map met .vsa-bestanden (recursief).",
    )
    text_cmd.add_argument(
        "-o",
        "--output",
        default=None,
        help=(
            "Schrijf platte tekst naar dit bestand i.p.v. stdout. "
            "Alleen bij precies één bronbestand."
        ),
    )
    text_cmd.add_argument(
        "--musescore",
        default=None,
        help="Pad naar MuseScore (alleen bij .mscz; default: auto).",
    )
    from .canonicity_gate import add_allow_noncanonical_arg as _add_c3_text

    _add_c3_text(text_cmd)

    taal_cmd = subparsers.add_parser(
        "taal",
        help="Vul of controleer YAML-taal in .vsa / .mvsa.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Default: vul een ontbrekende taal in-place in.\n"
            "--check = geen schrijven; exit 1 bij ontbrekende taal.\n"
            "Een aanduiding die het schrift tegenspreekt is altijd een fout.\n"
            "Mappen met de naam input worden bij een map-argument overgeslagen.\n"
            "\n"
            "voorbeelden:\n"
            "  vsa taal content-source\\catalogus --dry-run\n"
            "  vsa taal lied.mvsa --check\n"
            "\n"
            "Contract: docs/formats/taal-en-schrift.md"
        ),
    )
    taal_cmd.add_argument(
        "paths", nargs="+", help=".vsa / .mvsa-bestand, map (recursief), of catalogus-id."
    )
    taal_cmd.add_argument(
        "--check", action="store_true", help="Alleen controleren (geen schrijven)."
    )
    taal_cmd.add_argument(
        "--dry-run", action="store_true", help="Toon wat ingevuld zou worden."
    )

    zoektekst_cmd = subparsers.add_parser(
        "zoektekst",
        help=(
            "Vul of controleer YAML-zoektekst in canonieke .vsa / .mvsa "
            "(platte gezongen tekst voor editorzoeken)."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Default: schrijf/update zoektekst in-place.\n"
            "--check = geen schrijven; exit 1 bij ontbrekend/afwijkend veld.\n"
            "\n"
            "voorbeelden:\n"
            "  vsa zoektekst examples\\mvsa\\alleluia-toon-1.mvsa\n"
            "  vsa zoektekst examples\\mvsa --check\n"
            "  vsa zoektekst lied.vsa -o generated\\lied.zoektekst.vsa\n"
            "\n"
            "Contract: docs/formats/zoektekst.md"
        ),
    )
    zoektekst_cmd.add_argument(
        "paths",
        nargs="+",
        help=(
            ".vsa / .mvsa-bestand, map (recursief), of catalogus-id "
            "(docs/reference/cli/input-pad.md)."
        ),
    )
    zoektekst_cmd.add_argument(
        "--check",
        action="store_true",
        help="Alleen controleren (geen schrijven); exit 1 bij problemen.",
    )
    zoektekst_cmd.add_argument(
        "-o",
        "--output",
        default=None,
        help="Schrijf naar dit pad i.p.v. in-place (alleen bij één bronbestand).",
    )

    musicxml = subparsers.add_parser(
        "mxl",
        aliases=["musicxml"],
        help="Exporteer .vsa naar Coria-playback MusicXML (.mxl).",
        description=(
            "Schrijf een Coria-playback-.mxl uit .vsa (straat-puur). "
            "Zelfde vorm als mvsa mxl / mscz mxl: PATH [-o OUTPUT]. "
            "Default: sibling <bronnaam>.vsa.mxl. Alias: musicxml."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "voorbeelden:\n"
            "  vsa mxl examples\\minimal\\050_svg_demo.vsa\n"
            "  vsa mxl lied.vsa -o generated\\lied.mxl\n"
            "  vsa mxl lied.vsa --syllabify\n"
            "  vsa mxl examples\\minimal"
        ),
    )
    musicxml.add_argument(
        "path",
        help=".vsa-bestand of map met .vsa-bestanden (recursief).",
    )
    musicxml.add_argument(
        "-o",
        "--output",
        metavar="OUTPUT",
        default=None,
        help=(
            "Uitvoer-.mxl (default: sibling per bron). "
            "Alleen bij precies één bronbestand."
        ),
    )
    musicxml.add_argument("--config", default=None)
    musicxml.add_argument(
        "--format",
        choices=["musicxml", "mxl"],
        default=None,
        help=(
            "Uitvoerformaat wanneer -o geen expliciete extensie heeft "
            "(default: .mxl). Bij sibling-default: kies .mxl of .musicxml."
        ),
    )
    musicxml.add_argument(
        "--do",
        default=None,
        help="Grondtoon, bijv. F4 (overschrijft bestand-metadata).",
    )
    musicxml.add_argument(
        "--mode",
        default=None,
        help="Modus, bijv. major of minor (overschrijft bestand-metadata).",
    )
    musicxml.add_argument(
        "--tempo",
        default=None,
        help="Tempo in BPM (overschrijft bestand-metadata).",
    )
    musicxml.add_argument(
        "--musicxml-profile",
        choices=["playback", "engraving"],
        default=None,
        help=(
            "MusicXML-exportprofiel: playback (default, Coria/MuseScore) "
            "of engraving (expliciete maatstrepen, typografie)."
        ),
    )
    musicxml.add_argument(
        "--syllabify",
        action="store_true",
        help=(
            "Voeg tijdelijke lettergreepstreepjes toe vóór export "
            "(canonieke .vsa blijft ongewijzigd). C3-uitzondering voor "
            "deling; bronvalidate blijft gelden tenzij "
            "--allow-noncanonical."
        ),
    )
    from .canonicity_gate import add_allow_noncanonical_arg as _add_c3_mxl

    _add_c3_mxl(musicxml)

    _add_vsa_audio_format_parsers(subparsers)

    template = subparsers.add_parser(
        "template",
        help="vsa-template: valideren van formule-YAML.",
    )
    template_sub = template.add_subparsers(dest="template_command")
    t_validate = template_sub.add_parser(
        "validate",
        help="Valideer template.yaml (schema + documentregels).",
    )
    t_validate.add_argument(
        "path",
        help="template.yaml of map met template.yaml-bestanden.",
    )

    from .cli_vsa_mvsa import add_vsa_mvsa_parser

    add_vsa_mvsa_parser(subparsers)

    pdf = subparsers.add_parser(
        "pdf",
        help="Print-PDF uit .vsa (partituur via MuseScore).",
        description=(
            "Partituur-PDF via MuseScore. Alleen .vsa. "
            "Pagina-Markdown (index.md.pdf): markdown pdf. "
            "Bron .mvsa: mvsa pdf; bron .mscz: mscz pdf."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "voorbeelden:\n"
            "  vsa pdf examples\\minimal\\valid-demo.vsa\n"
            "  vsa pdf lied.vsa -o generated\\lied.pdf\n"
            "  markdown pdf index.md\n"
            "  mvsa pdf lied.mvsa\n"
            "  mscz pdf lied.mscz"
        ),
    )
    pdf.add_argument(
        "path",
        help=".vsa-bestand of map met .vsa-bestanden (recursief).",
    )
    pdf.add_argument(
        "-o",
        "--output",
        default=None,
        help=(
            "Uitvoer-.pdf (default: sibling <bronnaam>.pdf). "
            "Alleen bij precies één bronbestand."
        ),
    )
    pdf.add_argument(
        "--musescore",
        default=None,
        help="Pad naar MuseScore-executable (default: auto).",
    )
    from .canonicity_gate import add_allow_noncanonical_arg as _add_c4_vpdf

    _add_c4_vpdf(pdf)

    return parser
