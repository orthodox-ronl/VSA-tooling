# `*.translit-*.svg` — transliteratie-SVG

Afgeleide SVG waarin de transliteratie zichtbaar is voor scherm/download:
als **tweede schriftlaag** onder de brontekst, of (alleen `.vsa`, met
`--translit-alleen`) **op de plaats van** de brontekst. Start: [contract-index](contract-index.md).
Plan/diepte: [kerkslavisch-transliteratie](../plans/kerkslavisch-transliteratie.md).
Begrippen en namen: [taal en schrift](taal-en-schrift.md).

## Identiteit

| Veld     | Waarde                                                                |
| -------- | --------------------------------------------------------------------- |
| Extensie | `.translit-latn.svg` / `.translit-cyrl.svg` / `.translit.svg` (beide) |
| Rol      | Afgeleid schermproduct (bibliotheek publiceert per leaf)              |
| Sibling  | naast de notatiebron, bijv. `lied.vsa.translit-cyrl.svg`              |
| Wanneer  | Tweede schrift zichtbaar moet zijn naast of i.p.v. standaard-SVG      |

## Twee vormen

| Vorm       | Vlaggen                                    | Wat je ziet                                      |
| ---------- | ------------------------------------------ | ------------------------------------------------ |
| Twee regels | `--translit-modus latn` of `cyrl`          | Brontekst met transliteratie eronder             |
| Vervangend | idem plus `--translit-alleen` (`vsa svg`)  | Alles in het gevraagde schrift, geen tweede regel |

Bij `.vsa` zetten twee regels de hoogtetekens en lengtestrepen ver uit elkaar;
daarom gebruikt de bibliotheek daar de vervangende vorm. De vervangende vorm
tekent als de gewone [vsa-SVG](vsa-svg.md): zachte `-` verdwijnt, en tekst die
al in het gevraagde schrift staat blijft gelijk. De bestandsnaam is voor beide
vormen gelijk.

## Canoniciteit

Canoniek = zelfde muziek/layout-intentie als het SVG-pad van de bron, plus
zichtbare translit-laag volgens `--translit` / `--translit-modus`
(`latn` / `cyrl`). C1–C4:
[contract-index §C\*](contract-index.md#canoniciteit-en-conversiegates-c).

## Inhoud en metadata

Geen eigen frontmatter. Het gevraagde schrift filtert welke passages lyric 2
krijgen: `latn` zet Kerkslavisch in Latijns schrift, `cyrl` zet Nederlands in
Cyrillisch schrift. Een passage in een andere taal (`@taal ro`, `el`, …) krijgt
geen transliteratie.

De vroegere namen `nls` en `ksl` voor deze richtingen bestaan niet meer; zie
[taal en schrift](taal-en-schrift.md#namen).

Welke varianten een bron nodig heeft, bepaalt
`vsa.transliterate.translit_schriften_for_source`: alleen de gezongen tekst
telt, niet de stemregels, frontmatter of commentaar.

## Syllabificatie

**Zichtbare deling behouden** in de twee-regelige weergave (niet strippen zoals
`.lyrics.txt`). Hub: [syllabificatie](syllabificatie.md).

## Melisma en binding

Volgt het onderliggende partituur-/SVG-pad (S13 e.d.).

## Transliteratie

Dit product **is** de translit-laag. CLI-vlaggen: `--translit`,
`--translit-modus` op o.a. `mvsa score-ir --musicxml` / `mvsa mscz` / SVG-keten — zie
[`mvsa`](../reference/cli/mvsa.md).

## Stemmen en partijen

Zoals bron; de transliteratie staat als tweede tekstlaag (`<lyric number="2">`) in
`*.from-ir.musicxml` (`--translit`) — niet per se in deze SVG.

## Leesbaarheid

Zelfde stacking/font-eisen als [vsa-svg](vsa-svg.md) / [mvsa-svg](mvsa-svg.md);
tweede lyric-regel mag de eerste niet onleesbaar bedekken (consumer/layout).

## Herkomst

Bibliotheek/products-pad; niet altijd universele meta-key — documenteer in
consumer als je runt. Tooling-merge waar de CLI dat schrijft.

## Conversies

Bron `.vsa`/`.mvsa` (+ translit-vlaggen) → SVG/MSCZ/MXL met lyric 2.
Zie man-pagina `mvsa` en bibliotheek `scripts\products.cmd`.

## Validatie

Visueel + consumer-checks; bron moet canonieke lyrics hebben (C3).

## Zie ook

- [vsa-svg](vsa-svg.md) · [mvsa-svg](mvsa-svg.md)
- [Formaten & CLI — overzicht](index.md)
