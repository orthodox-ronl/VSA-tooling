"""Gedeelde optiegroepen (translit, partituurstijl, lyrics-taal) en hun kwargs.

Verplaatst uit ``vsa.cli`` (migratieplan stap 10); ``cli`` importeert de namen opnieuw.
"""

from __future__ import annotations

import argparse


def _add_translit_args(
    parser: argparse.ArgumentParser, *, with_as_parts: bool = False
) -> None:
    """``--translit`` + ``--translit-modus``; optioneel ``--translit-as-parts``."""
    parser.add_argument(
        "--translit",
        action="store_true",
        help=(
            "Tweede lyric-laag (number=2): transliteratie in het andere schrift "
            "(filter met --translit-modus)."
        ),
    )
    parser.add_argument(
        "--translit-modus",
        choices=("latn", "cyrl"),
        default=None,
        dest="translit_modus",
        help=(
            "Schrift van de transliteratie: latn = Latijns schrift (bij "
            "Kerkslavisch), cyrl = Cyrillisch schrift (bij Nederlands). "
            "Zonder deze vlag (met --translit): beide. "
            "Alleen --translit-modus impliceert --translit."
        ),
    )
    if with_as_parts:
        parser.add_argument(
            "--translit-as-parts",
            action="store_true",
            dest="translit_as_parts",
            help=(
                "Alleen bij .mvsa: Coria-extra parts (volume 0). "
                "Auto-translit: Soprano (nl, cyrl) of (ksl, latn); "
                "parallelle L/L1: labels via @taal. Impliceert --translit. Alleen playback."
            ),
        )


def _cli_translit_kwargs(args) -> dict:
    """Gemeenschappelijke kwargs voor mvsa-export met translit."""
    modus = getattr(args, "translit_modus", None)
    translit = bool(getattr(args, "translit", False)) or modus is not None
    kwargs: dict = {
        "translit": translit,
        "translit_modus": modus if modus is not None else "both",
    }
    if hasattr(args, "translit_as_parts"):
        kwargs["translit_as_parts"] = bool(args.translit_as_parts)
    return kwargs


def _add_partituur_style_args(parser: argparse.ArgumentParser) -> None:
    """Shared MuseScore Style overrides (systeemafstand + fonts; partituur/muziek)."""
    parser.add_argument(
        "--compact",
        action="store_true",
        help=(
            "Dichtste Style-baseline: systeemafstand min=max 7 spatium, "
            "lyric-clearance 0.1 (SA/TB), boven-/ondermarge 5 mm, "
            "maat-spreiding 1.6. Andere Style-opties winnen van deze preset. "
            "Niet bij --layout plain."
        ),
    )
    parser.add_argument(
        "--min-system-distance",
        type=float,
        metavar="SP",
        default=None,
        dest="min_system_distance",
        help=(
            "Minimale afstand tussen systemen (MuseScore Style, spatium-eenheden). "
            "Default bij partituur/muziek: 8. Niet bij --layout plain."
        ),
    )
    parser.add_argument(
        "--max-system-distance",
        type=float,
        metavar="SP",
        default=None,
        dest="max_system_distance",
        help=(
            "Maximale afstand tussen systemen (MuseScore Style, spatium-eenheden). "
            "Default bij partituur/muziek: 14. Niet bij --layout plain."
        ),
    )
    parser.add_argument(
        "--staff-distance",
        type=float,
        metavar="SP",
        default=None,
        dest="staff_distance",
        help=(
            "Afstand tussen notenbalken binnen één systeem (MuseScore Style "
            "staffDistance + accolade, spatium). Geen vaste default in Style "
            "(MuseScore + lyrics). Niet bij --layout plain."
        ),
    )
    parser.add_argument(
        "--page-margin-top",
        type=float,
        metavar="MM",
        default=None,
        dest="page_margin_top",
        help=(
            "Bovenmarge van de pagina in millimeters (MuseScore Style). "
            "Default bij partituur/muziek: 15. Niet bij --layout plain."
        ),
    )
    parser.add_argument(
        "--page-margin-bottom",
        type=float,
        metavar="MM",
        default=None,
        dest="page_margin_bottom",
        help=(
            "Ondermarge van de pagina in millimeters (MuseScore Style). "
            "Default bij partituur/muziek: 15. Niet bij --layout plain."
        ),
    )
    parser.add_argument(
        "--lyrics-font",
        metavar="FACE",
        default=None,
        dest="lyrics_font",
        help=(
            "Lettertype voor zangtekst (lyrics). Default: Source Sans 3. "
            "Niet bij --layout plain."
        ),
    )
    parser.add_argument(
        "--lyrics-font-size",
        type=float,
        metavar="PT",
        default=None,
        dest="lyrics_font_size",
        help="Puntgrootte voor zangtekst. Default: 13. Niet bij --layout plain.",
    )
    parser.add_argument(
        "--cue-font",
        metavar="FACE",
        default=None,
        dest="cue_font",
        help=(
            "Lettertype voor cues (@tekst / SystemText). Default: Source Sans 3. "
            "Niet bij --layout plain."
        ),
    )
    parser.add_argument(
        "--cue-font-size",
        type=float,
        metavar="PT",
        default=None,
        dest="cue_font_size",
        help="Puntgrootte voor cues. Default: 12. Niet bij --layout plain.",
    )
    parser.add_argument(
        "--measure-spacing",
        type=float,
        metavar="F",
        default=None,
        dest="measure_spacing",
        help=(
            "Horizontale maat-afstand (MuseScore Style measureSpacing). "
            "Default: 1.2 (bij --compact: 1.6). Hoger = meer spreiding. "
            "Niet bij --layout plain. Lost geen cue-brede maten op "
            "(aparte maat-width)."
        ),
    )


def _partituur_style_kwargs(args) -> dict:
    """Keyword args for export_mvsa_to_mscz/pdf/svg Style overrides."""
    from .mscz_partituur import apply_compact_style_preset

    kw = {
        "min_system_distance": getattr(args, "min_system_distance", None),
        "max_system_distance": getattr(args, "max_system_distance", None),
        "staff_distance": getattr(args, "staff_distance", None),
        "page_margin_top_mm": getattr(args, "page_margin_top", None),
        "page_margin_bottom_mm": getattr(args, "page_margin_bottom", None),
        "lyrics_min_top_distance": None,
        "lyrics_min_bottom_distance": None,
        "lyrics_min_distance": None,
        "lyrics_font": getattr(args, "lyrics_font", None),
        "lyrics_font_size": getattr(args, "lyrics_font_size", None),
        "cue_font": getattr(args, "cue_font", None),
        "cue_font_size": getattr(args, "cue_font_size", None),
        "measure_spacing": getattr(args, "measure_spacing", None),
    }
    if getattr(args, "compact", False):
        kw = apply_compact_style_preset(kw)
    return kw


def _has_partituur_style_cli(args) -> bool:
    if getattr(args, "compact", False):
        return True
    kw = _partituur_style_kwargs(args)
    return any(v is not None for v in kw.values())


def _add_lyrics_lang_arg(parser) -> None:
    parser.add_argument(
        "--lyrics-lang",
        choices=("auto", "nl", "ksl"),
        default="auto",
        help=(
            "Woordenlijst: auto = per woord Latijns schrift→nl / Cyrillisch schrift→ksl; "
            "of forceer alleen nl / ksl. Default: auto."
        ),
    )
