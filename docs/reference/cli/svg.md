# `vsa svg` — .vsa naar muziek-only SVG

!!! note "Waartoe"
    Eén of meer `.vsa`-bestanden als SVG-afbeelding voor het **scherm**
    (alleen notatie, geen titel). Zelfde productrol als
    [`mvsa svg`](mvsa.md#mvsa-svg) → `.mvsa.svg`: sibling
    `<bronnaam>.vsa.svg` naast de bron. Geen Markdown-pipeline — daarvoor
    [`vsa process`](process.md) of [`vsa build-markdown`](build-markdown.md).

## Synopsis

```text
vsa svg [-h] [--config CONFIG] [--max-line-width MAX_LINE_WIDTH]
        [--translit] [--translit-modus {latn,cyrl}] [--translit-alleen]
        [--engine {vsa,eigen}] [--view {notes,vsa-notes}]
        [--system-width PX] [--systemen N]
        [--bogen {standaard,onder,auto,boven}] [--stokken {standaard,omhoog}]
        [--balken {lettergreep,tel}] [-o OUTPUT] input
```

**Invoer:** `input` mag één `.vsa` **of** een map zijn (recursief). Default
per bron: sibling ``<bronnaam>.vsa.svg`` (zie [derived pad](../../formats/vsa-svg.md)).
`-o` / `--output` alleen bij precies één bronbestand. Zie
[Invoer bestand of map](input-pad.md).

## Beschrijving

`vsa svg` leest `.vsa`, lost `@include-vsa` op indien aanwezig, parset de
[VSA-notatie](@bron) en rendert naar SVG via de native VSA-renderer
(andere visuals dan MuseScore-`mvsa svg`, dezelfde rol: muziek-only op
scherm). Dit commando verwerkt **geen** Markdownblokken — voor Markdown
met [VSA-blokken](@) gebruik je [`vsa process`](process.md) of
[`vsa build-markdown`](build-markdown.md).

In de standaard-``.vsa.svg`` verdwijnen zachte lettergreepstreepjes uit de
zichtbare lyrics (`hei-lig` → `heilig`); een hard `=` blijft als gewoon
streepje zichtbaar. Dat volgt het formatcontract
[vsa-SVG — Syllabificatie](../../formats/vsa-svg.md#syllabificatie).

Met `--translit` / `--translit-modus` (vorm A): onder elke gezongen tekst
een tweede regel met transliteratie; in scopes de volgorde EHM → bron →
translit → ELM. Bij translit blijft de zing-deling (soft `-`) zichtbaar.
Regelbreedte en `viewBox` meten `max(bron, translit)` per lettergreep,
zodat bredere Cyrillische regels niet rechts afkappen. Zie
[productmodel §5a](../../plans/kerkslavisch-transliteratie.md#5a-besluiten-productmodel-nu).

Met `--translit-alleen` (samen met `--translit-modus`): geen tweede regel,
maar de transliteratie op de plaats van de brontekst. Hoogtetekens en
lengtestrepen staan dan weer direct bij de gelezen tekst. Verder tekent het
als de standaard-``.vsa.svg`` (zachte lettergreepstreepjes verdwijnen). Tekst
die al in het gevraagde schrift staat, blijft gelijk. De bestandsnaam is
dezelfde als zonder deze vlag.

## Partituur met de eigen muziekrenderer (`--engine eigen`)

Met `--engine eigen` tekent `vsa svg` geen VSA-notatie, maar een
**eenstemmige partituur**: een notenbalk met G-sleutel en de tekst eronder,
met de eigen muziekrenderer (dezelfde als
[`mvsa svg --engine eigen`](mvsa.md#mvsa-svg)). Er komt geen MuseScore,
MusicXML of `.mvsa` aan te pas en er worden geen stemmen bij verzonnen. Elke
bronregel wordt een eigen maat; korte maten komen samen op één regel als ze
passen, een te lange bronregel breekt af op een woordgrens. Tekst die niet gezongen wordt (strofenummer, `refrein`) staat
boven de balk. Zie [eigen partituur-SVG](../../formats/eigen-partituur-svg.md)
(O35/O36, §Conversies).

| `--view`            | Beeld                            | Sibling-naam                         |
| ------------------- | -------------------------------- | ------------------------------------ |
| `notes` (default)   | alleen de noten                  | `<bronnaam>.vsa.eigen-notes.svg`     |
| `vsa-notes`         | noten met de VSA-strepen eronder | `<bronnaam>.vsa.eigen-vsa-notes.svg` |

Met `--translit` / `--translit-modus` krijgt de naam er
`.translit-latn`, `.translit-cyrl` of `.translit` bij (bijvoorbeeld
`….vsa.eigen-notes.translit-cyrl.svg`). Bij `--engine eigen` gelden
`--translit-alleen` en `--max-line-width` niet; de regelbreedte zet je met
`--system-width` (default 1270).

**Eenstemmige notatie (O38).** De partituur volgt standaard de gewone
regels voor eenstemmige muziek. Een noot onder de middelste lijn van de
notenbalk krijgt een stok omhoog, een noot op of boven die lijn een stok
omlaag. Noten onder één balk krijgen samen één richting: de noot die het
verst van de middelste lijn ligt beslist (bij gelijke afstand omlaag). Met
`--stokken omhoog` krijgen alle noten een stok omhoog (zoals de sopraan in
een vierstemmige partituur).

**Balken (O40).** Standaard (`--balken lettergreep`) volgt de partituur de
traditionele manier van zangmuziek: een balk verbindt alleen noten die op één
lettergreep gezongen worden (een melisma). Een achtste met een eigen
lettergreep krijgt een vlaggetje. Met `--balken tel` komen er balken per tel,
zoals in moderne uitgaven.

Melismabogen, met `--bogen`:

| Waarde                | Wat er gebeurt                                                                                          |
| --------------------- | ------------------------------------------------------------------------------------------------------- |
| `standaard` (default) | Aan de kant van de noten, tegenover de stokken: alle stokken omhoog, dan onder; anders boven.           |
| `onder`               | Elke boog onder de noten. Past hij niet boven de tekst, dan schuift de tekst (en de VSA-strook) omlaag. |
| `auto`                | Onder de noten als hij boven de tekst/VSA-strook past, anders boven.                                    |
| `boven`               | Altijd boven de noten.                                                                                  |

**Dichter of ruimer.** Hoeveel maten op een regel komen, hangt af van de
regelbreedte en de tekst: de ruimte tussen de noten volgt vooral de breedte
van de lettergrepen. Met een grotere `--system-width` komen er meer maten op
een regel (indikken), met een kleinere minder (verruimen). Het plaatje wordt
op het scherm of blad even breed getoond, dus bij een grotere regelbreedte
wordt alles (noten en tekst) evenredig kleiner. Voorbeeld: Moeder-Godslied
ontslapen-moeder-gods hemelum heeft bij 1270 twaalf regels en bij 1500 acht.
Makkelijker is `--systemen N` (O39): dan zoekt het programma zelf de
regelbreedte waarbij het stuk N regels krijgt (minder regels = dichter, meer
= ruimer). Lukt precies N niet, dan komt het dichtstbijzijnde aantal. Deze plaatjes zijn geen standaardproduct:
er komt geen key in `products-meta.json`.

`vsa svg` valideert de invoer niet expliciet vooraf; een parsefout leidt tot
een foutmelding en exitcode `1`. Draai bij twijfel eerst
[`vsa validate`](validate.md).

Bij sibling-output (default) merget `vsa svg` product-key `svg` in
`{stam}.vsa.products-meta.json` — zie [products-meta](../../formats/products-meta.md).

## Argumenten en opties

| Naam                                   | Verplicht | Betekenis                                                                   | Default                                                                                                 | Beperkingen                          |
| -------------------------------------- | --------- | --------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------- | ------------------------------------ |
| `input`                                | Ja        | `.vsa`-bestand of map met `.vsa`-bestanden.                                 | —                                                                                                       | Moet bestaan.                        |
| `-o` / `--output` OUTPUT               | Nee       | Uitvoer-``.svg``.                                                           | Sibling ``.vsa.svg``; met translit: ``.translit-latn.svg`` / ``.translit-cyrl.svg`` / ``.translit.svg`` | Alleen bij precies één bronbestand.  |
| `--config CONFIG`                      | Nee       | Pad naar een alternatief `vsa.toml`.                                        | Auto-detectie van `vsa.toml`                                                                            | —                                    |
| `--max-line-width MAX_LINE_WIDTH`      | Nee       | Maximale SVG-regelbreedte voordat wordt afgebroken.                         | `max-line-width` uit `vsa.toml`, anders `800`                                                           | Getal (float)                        |
| `--translit`                           | Nee       | Tweede tekstregel (vorm A): transliteratie onder de bron.                   | uit                                                                                                     | —                                    |
| `--translit-modus {latn,cyrl}`         | Nee       | Schrift van de transliteratie + sibling-naam.                               | beide (als alleen `--translit`)                                                                         | Impliceert `--translit`.             |
| `--translit-alleen`                    | Nee       | Transliteratie vervangt de brontekst (geen tweede regel).                   | uit                                                                                                     | Vereist `--translit-modus`.          |
| `--engine {vsa,eigen}`                 | Nee       | `vsa`: VSA-notatie. `eigen`: eenstemmige partituur (muziekrenderer).        | `vsa`                                                                                                   | —                                    |
| `--view {notes,vsa-notes}`             | Nee       | Beeld bij `--engine eigen`: noten, of noten met VSA-strepen.                | `notes`                                                                                                 | Alleen bij `--engine eigen`.         |
| `--system-width PX`                    | Nee       | Regelbreedte in tekening-eenheden bij `--engine eigen`.                     | `1270`                                                                                                  | Alleen bij `--engine eigen`.         |
| `--systemen N`                         | Nee       | Zoek de regelbreedte waarbij het stuk N systemen krijgt (O39).              | —                                                                                                       | Alleen bij `--engine eigen`; N ≥ 1.  |
| `--bogen {standaard,onder,auto,boven}` | Nee       | Melismabogen bij `--engine eigen` (O38).                                    | `standaard`                                                                                             | Alleen bij `--engine eigen`.         |
| `--stokken {standaard,omhoog}`         | Nee       | Stokrichting bij `--engine eigen` (O38).                                    | `standaard`                                                                                             | Alleen bij `--engine eigen`.         |
| `--balken {lettergreep,tel}`           | Nee       | Balken bij `--engine eigen` (O40): per lettergreep of per tel.              | `lettergreep`                                                                                           | Alleen bij `--engine eigen`.         |
| `-h`, `--help`                         | Nee       | Toon hulp voor dit subcommando.                                             | —                                                                                                       | —                                    |

## Output

- **stdout**: `SVG geschreven naar: <pad>` per geschreven bestand.
- **Bestand**: sibling ``.vsa.svg`` of het pad uit `-o`.
- Geen Markdown wordt gelezen of geschreven.

## Exit status

| Exitcode | Betekenis                              |
| -------- | -------------------------------------- |
| `0`      | SVG succesvol geschreven.              |
| `1`      | Pad ontbreekt, lege map, of parsefout. |

## Voorbeelden — succes

Sibling naast de bron (bibliotheek-productnaam):

```cmd
vsa svg examples\docs-walkthroughs\svg-phrase-kort.vsa
```

Verwachte richting: `….svg-phrase-kort.vsa.svg` naast het `.vsa`.

Expliciet pad:

```cmd
vsa svg examples\minimal\050_svg_demo.vsa -o tmp\demo.svg
```

```text
SVG geschreven naar: tmp\demo.svg
```

Met een aangepaste regelbreedte:

```cmd
vsa svg examples\minimal\100_multiline_demo.vsa -o tmp\demo-smal.svg --max-line-width 400
```

Eenstemmige partituur met de eigen muziekrenderer:

```cmd
vsa svg examples\minimal\050_svg_demo.vsa --engine eigen
vsa svg examples\minimal\050_svg_demo.vsa --engine eigen --view vsa-notes
```

Verwachte richting: `050_svg_demo.vsa.eigen-notes.svg` en
`050_svg_demo.vsa.eigen-vsa-notes.svg` naast het `.vsa`.

Map → sibling-SVG per `.vsa` in die boom:

```cmd
vsa svg examples\minimal
```

!!! note "Validatie vs. SVG"
    `examples\minimal\050_svg_demo.vsa` faalt op `vsa validate` (semantische
    hoogte-mismatch), maar rendert wel gewoon met `vsa svg` — dit commando
    voert geen semantische controle uit. Draai `vsa validate` eerst als je
    zeker wilt zijn van [geldige VSA-notatie](@).

## Voorbeelden — falen

```cmd
vsa svg pad\dat\niet\bestaat.vsa
```

Verwachte richting (stderr): pad niet gevonden; exitcode `1`.

Fix: controleer het invoerpad, bijvoorbeeld met `dir`.

Parsefout (onafgesloten [scope](@)) — voorbeeldinvoer met `{tekst` zonder `}`:

```cmd
vsa svg kapot.vsa
```

Verwachte richting: foutmelding op stderr, exitcode `1`.

Fix: draai eerst `vsa validate kapot.vsa` voor exacte foutcode en
regel/kolom; herstel de [VSA-notatie](@bron); daarna opnieuw `vsa svg`.

## Zie ook

- [Invoer bestand of map](input-pad.md)
- [vsa-SVG (formaat)](../../formats/vsa-svg.md) — sibling-product naast `.vsa`
- [`mvsa svg`](mvsa.md#mvsa-svg) — zelfde productrol voor `.mvsa` (MuseScore)
- [`vsa validate`](validate.md) — controleer [VSA-notatie](@bron) vóór het renderen.
- [`vsa process`](process.md) — SVG's genereren uit meerdere Markdownbestanden.
- [`vsa build-markdown`](build-markdown.md) — SVG's + Hugo-Markdown in één stap.
- Workflow-uitleg: [svg-export.md](../../guides/svg-export.md)
- Bron-contract (SVG als exporttype): [conversie-vsa-svg](https://orthodox-ronl.github.io/bron/reference/conversie-vsa-svg/), [exporttype-svg](https://orthodox-ronl.github.io/bron/reference/exporttype-svg/)
