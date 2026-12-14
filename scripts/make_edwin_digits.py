"""Maak assets/fonts/edwin/VsaMaatcijfers-Italic.woff2 uit Edwin-Italic.otf.

Alleen de cijfers 0-9 (maatnummers en triool-cijfers). De OFL staat de naam
"Edwin" niet toe voor een aangepaste versie, daarom een eigen naam.
Alleen nodig als Edwin-Italic.otf verandert; vraagt ``fonttools`` en ``brotli``.
"""

from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

EDWIN = Path(__file__).resolve().parents[1] / "assets" / "fonts" / "edwin"
NAAM = "VSA Maatcijfers"
PSNAAM = "VSAMaatcijfers-Italic"


def main() -> None:
    font = TTFont(EDWIN / "Edwin-Italic.otf", recalcTimestamp=False)
    opties = subset.Options()
    opties.name_IDs = ["*"]  # copyright en licentie (OFL) blijven in het bestand
    subsetter = subset.Subsetter(opties)
    subsetter.populate(text="0123456789")
    subsetter.subset(font)

    namen = {1: NAAM, 2: "Italic", 3: PSNAAM, 4: f"{NAAM} Italic", 6: PSNAAM,
             16: NAAM, 17: "Italic"}
    for record in font["name"].names:
        if record.nameID in namen:
            record.string = namen[record.nameID]
    cff = font["CFF "].cff
    cff.fontNames = [PSNAAM]
    top = cff.topDictIndex[0]
    top.FullName = f"{NAAM} Italic"
    top.FamilyName = NAAM

    font.flavor = "woff2"
    font.save(EDWIN / "VsaMaatcijfers-Italic.woff2")


if __name__ == "__main__":
    main()
