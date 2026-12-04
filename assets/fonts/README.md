# Fonts

| Map / bestand                                      | Gebruik                                      | Licentie                          |
| -------------------------------------------------- | -------------------------------------------- | --------------------------------- |
| `DejaVuSans.ttf` / `dejavu-sans-ttf-2.37/`         | Metrics / legacy                             | DejaVu (zie `LICENSE` in die map) |
| `leland/Leland.otf`                                | Muziekfont (SMuFL); contouren in `bravura_glyphs.py` | OFL 1.1 (`leland/LICENSE.txt`)    |
| `edwin/Edwin-Italic.otf`                           | Maatnummers in eigen partituur-SVG           | OFL 1.1 (`edwin/LICENSE.txt`)     |

Bronnen:

- Leland: https://github.com/MuseScoreFonts/Leland
- Edwin: https://github.com/MuseScoreFonts/Edwin

De eigen SVG-embed (`eigen_svg`) zet Edwin Italic als `@font-face` in de
uitvoer. Alle muziekglyphs (K2) zijn Leland-contouren in
`src/vsa/bravura_glyphs.py` (plus haakpaden inline). Het `.otf`-bestand
is de extractiebron en OFL-herkomst.
