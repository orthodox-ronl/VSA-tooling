# CoriB / S8-recite (testcorpus voor de eigen SVG)

Vier `.mvsa`-stukken met lange `()`-recite. De eigen SVG-tekenaar
(`mvsa svg --engine eigen`, zie [eigen-partituur-svg](../../../docs/formats/eigen-partituur-svg.md))
moet daar het S8-beeld halen; MuseScore (`.mvsa.svg`, door de beheerder
gemaakt met `mvsa svg`) is de referentie.

Contract: checklist **S8** ([canonical-checklists](../../../docs/formats/canonical-checklists.md)),
CoriB [corib-mvp](../../../docs/plans/corib-mvp.md).

## Corpus

| Bron (`.mvsa`)                       | Waarom                                  |
| ------------------------------------ | --------------------------------------- |
| `alleluia-toon-8.mvsa`               | Canonieke lange `()`-recite             |
| `alleluia-toon-3.mvsa`               | Korte recite + zelfde-toon-vervolg → S8 |
| `alleluia-toon-2.mvsa`               | Extra lange `()`-recite                 |
| `derde-antifoon-zondag-hemelum.mvsa` | Langere praktijkcasus (veel recite)     |

Een `.mvsa.pdf` hoort niet in deze map.

## Eindbeeld S8

Al = gewone noot → le = stokloze breve (`||O||`) → middenlettergrepen =
**alleen tekst** (geen nootkoppen) → laatste noot → cadens. Lyrics in
Source Sans 3. Pixel-pariteit met MuseScore is geen eis.

De test staat in `tests/test_eigen_svg.py` (`test_s8_recite_*`).

## Beelden maken

```cmd
cd /d C:\Git\orthodox-ronl\VSA-tooling
mvsa svg examples\bug-cases\corib\alleluia-toon-8.mvsa --engine eigen --view notes
mvsa svg examples\bug-cases\corib\alleluia-toon-8.mvsa --engine eigen --view vsa-notes
```

## S13 / T «lu» (alleluia-toon-2)

Een gestipte hele noot uit same-pitch-collapse kreeg in Score-IR per ongeluk
ELM `~`. Fix: ELM `__.` (+ `lyricIndex` per stem-volgorde, niet S-event-index).
Zie [score-ir](../../../docs/formats/score-ir.md) en [partituur-ir §4.4](../../../docs/plans/partituur-ir.md).
