# Source Sans 3 voor de eigen muziekrenderer

Zelfde lyric-font als MuseScore Style (SIL Open Font License, zie
[LICENSE.md](LICENSE.md)).

- `source-sans-3-*.woff2` (latijns) en `source-sans-3-cyrillic-*.woff2`
  (Cyrillisch) komen van
  [Fontsource Source Sans 3](https://www.npmjs.com/package/@fontsource/source-sans-3).
  `src/vsa/eigen_svg.py` bedt ze als `@font-face` in de uitvoer-SVG in; de
  Cyrillische alleen als het blad Cyrillische tekst heeft.
- `SourceSans3-*.ttf` (alle schriften in een bestand) komen van
  [Adobe source-sans](https://www.npmjs.com/package/source-sans). Wie het SVG
  naar PDF omzet zonder browser (bijvoorbeeld de blad-PDF van de bibliotheek)
  gebruikt deze, omdat zulke omzetters `@font-face` niet lezen.
