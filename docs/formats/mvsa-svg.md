# Partituur-SVG uit `.mvsa` of `.mscz` (koormap-brug)

Afgeleide **kale partituur-SVG**, inhoudshoogte na trim. Alleen muziek —
**geen** titel, copyright, colofon. Start: [contract-index](contract-index.md).

## Identiteit

| Veld     | Waarde                                     |
| -------- | ------------------------------------------ |
| Extensie | `.svg` (sibling `{bron}.svg`)              |
| Rol      | Standaardproduct (meta-key `svg`)          |
| Sibling  | bijv. `lied.mvsa.svg`, `lied.mscz.svg`     |
| Wanneer  | Scherm-fallback + bouwsteen `index.md.pdf` |

Productvorm: **één tall-SVG** (compact Style), geen A4-bladreeks.

## Canoniciteit

Canoniek = layout `muziek` / compact tall; blad-chrome gestript. C1–C4:
[contract-index §C\*](contract-index.md#canoniciteit-en-conversiegates-c).
Layout: [`.mscz` layoutprofielen](mscz.md#layoutprofielen---layout).

## Inhoud en metadata

Geen frontmatter. Default witte achtergrond; `--transparent` leeg.

## Syllabificatie

Underlay volgens MuseScore/OSMD/eigen-pad. **Contract (L3/K4):** een
partituur-SVG (`.mvsa.svg`, `.mscz.svg`, en `--engine eigen`) toont
**alle** lettergreep-streepjes — ook binnen recite (`wor-de ge-hei-ligd`)
en bij melisma’s (`ko_-me_`), net als `.mvsa.mxl`. De afgeleide `.vsa.svg`
toont ze juist **niet** ([vsa-svg](vsa-svg.md)).
Schermstrip waar van toepassing — [syllabificatie](syllabificatie.md).
Lyric-bboxes niet aan elkaar plakken (trailing space / postprocess).

## Melisma en binding

S13 / R7 via partituurketen; OSMD- en eigen-pad: zelfde bedoeling.

## Transliteratie

Standaardproduct-SVG: zie [translit-svg](translit-svg.md).
`--engine eigen --translit`: tweede lyric-laag in hetzelfde SVG
(schrift `latn` / `cyrl`).

## Stemmen en partijen

SA/TB zoals partituur-bron.

## Leesbaarheid

Trim `viewBox` op getekende inhoud; lyric-spacing ~0,45 spatium na export.
OSMD: S8 A1-adapter — [osmd-s8-recite](../plans/osmd-s8-recite.md).
Eigen schilder: Source Sans 3; letterhoogte ≈ 2,6 × balkstap (L2/K1;
default ≈ 23 pt zangtekst / 22 pt cues bij `SP=12`); zie
[eigen-partituur-svg](../plans/eigen-partituur-svg.md).

## Herkomst

Merge key `svg` in [products-meta](products-meta.md) voor
`musescore`/`osmd`. `--engine eigen` schrijft **geen** products-meta.

## Conversies

| Bron    | CLI                                                                          |
| ------- | ---------------------------------------------------------------------------- |
| `.mvsa` | [`mvsa svg`](../reference/cli/mvsa.md#mvsa-svg) (default compact)            |
| `.mscz` | [`mscz svg`](../reference/cli/mscz.md)                                       |
| OSMD    | `mvsa svg --engine osmd` (Score-IR → from-ir → headless OSMD)                |
| Eigen   | `mvsa svg --engine eigen` (Score-IR → eigen schilder; geen standaardproduct) |

## Validatie

Visueel + versheid; S8 bij `--engine osmd`; eigen: `tests/test_eigen_svg.py`.

---

## Recite / OSMD / eigen (type-specifiek)

`--engine osmd`: Score-IR → [from-ir](from-ir.md) →
[`scripts/osmd-svg`](https://github.com/orthodox-ronl/VSA-tooling/tree/main/scripts/osmd-svg)
(S8 spacer-hide + breve-pad). Scherm-hoofdpad site: OSMD-embed
([kale-muziek-svg](../plans/kale-muziek-svg-en-uitgaven.md) §4).

`--engine eigen`: Score-IR → `vsa.eigen_svg` met `--view notes` /
`vsa-notes` / `vsa`. Sibling `lied.mvsa.eigen-….svg`. Geen vervanging van
`lied.mvsa.svg`. Soft hyphen (L3/K4) volgt Score-IR-syllabic.

```cmd
cd /d C:\Git\orthodox-ronl\VSA-tooling
scripts\mvsa.cmd svg examples\mvsa\1a-vredeslitanie.mvsa -o generated\spike-svg\1a-muziek.svg
scripts\mscz.cmd svg generated\spike-mscz\1a.mscz -o generated\spike-svg\1a-from-mscz.svg
mvsa svg examples\mvsa\1a-vredeslitanie.mvsa -o generated\spike-svg\1a-osmd.svg --engine osmd
mvsa svg examples\mvsa\1a-vredeslitanie.mvsa --engine eigen --view vsa-notes
```

## Zie ook

- [score-ir](score-ir.md) · [`.mscz`](mscz.md) · [vsa-svg](vsa-svg.md)
- [eigen-partituur-svg](../plans/eigen-partituur-svg.md)
- [Formaten & CLI — overzicht](index.md)
