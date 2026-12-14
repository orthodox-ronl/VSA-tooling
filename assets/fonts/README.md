# Fonts

| Map / bestand                                      | Gebruik                                      | Licentie                          |
| -------------------------------------------------- | -------------------------------------------- | --------------------------------- |
| `DejaVuSans.ttf` / `dejavu-sans-ttf-2.37/`         | Metrics / legacy                             | DejaVu (zie `LICENSE` in die map) |
| `leland/Leland.otf`                                | Muziekfont (SMuFL); contouren in `bravura_glyphs.py` | OFL 1.1 (`leland/LICENSE.txt`)    |
| `edwin/Edwin-Italic.otf`                           | Bron maatcijfers; letters bij blad-PDF       | OFL 1.1 (`edwin/LICENSE.txt`)     |
| `edwin/VsaMaatcijfers-Italic.woff2`                | Maat- en triool-cijfers in eigen SVG         | OFL 1.1 (`edwin/LICENSE.txt`)     |

Bronnen:

- Leland: https://github.com/MuseScoreFonts/Leland
- Edwin: https://github.com/MuseScoreFonts/Edwin

De eigen SVG-embed (`eigen_svg`) zet alleen de cijfers 0-9 uit Edwin Italic als
`@font-face` in de uitvoer (het hele lettertype maakte elk plaatje ca. 160 kB
groter). Een aangepaste versie mag volgens de OFL niet "Edwin" heten, daarom
`VSA Maatcijfers`. Opnieuw maken (alleen als Edwin verandert):
`python scripts/make_edwin_digits.py` (vraagt `fonttools` en `brotli`). Alle muziekglyphs (K2) zijn Leland-contouren in
`src/vsa/bravura_glyphs.py` (plus haakpaden inline). Het `.otf`-bestand
is de extractiebron en OFL-herkomst.
