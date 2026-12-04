# Fonts

| Map / bestand                                      | Gebruik                                      | Licentie                          |
| -------------------------------------------------- | -------------------------------------------- | --------------------------------- |
| `DejaVuSans.ttf` / `dejavu-sans-ttf-2.37/`         | Metrics / legacy                             | DejaVu (zie `LICENSE` in die map) |
| `leland/Leland.otf`                                | Muziekfont (SMuFL); haakpaden in eigen SVG   | OFL 1.1 (`leland/LICENSE.txt`)    |
| `edwin/Edwin-Italic.otf`                           | Maatnummers in eigen partituur-SVG           | OFL 1.1 (`edwin/LICENSE.txt`)     |

Bronnen:

- Leland: https://github.com/MuseScoreFonts/Leland
- Edwin: https://github.com/MuseScoreFonts/Edwin

De eigen SVG-embed (`eigen_svg`) zet Edwin Italic als `@font-face` in de
uitvoer. De systeemhaak gebruikt de Leland-contouren `bracketTop` /
`bracketBottom` als vaste paden (schaal `0.004 * sp`); het `.otf`-bestand
hoort bij het project voor herkomst en eventuele latere glyphs.
