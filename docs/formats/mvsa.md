# `.mvsa` — meerstemmige tekstbron (draft)

Tekstbron met lyrics-regel(s) en stemregels (typisch L + SATB). Draft-spec:
[specification-mvsa](../specification-mvsa/README.md). Tutorial:
[mvsa schrijven 101](../guides/mvsa-schrijven-101.md). Start:
[contract-index](contract-index.md).

## Identiteit

| Veld     | Waarde                                      |
| -------- | ------------------------------------------- |
| Extensie | `.mvsa`                                     |
| Rol      | Canonieke **notatiebron** (geen meta-key)   |
| Sibling  | Bestandsnaam = bronnaam (bijv. `lied.mvsa`) |
| Wanneer  | Meerstemmige catalogus- of schetsbron       |

## Canoniciteit

Canoniek = [syntax](../specification-mvsa/syntax.md) /
[semantiek](../specification-mvsa/semantics.md) /
[validatie](../specification-mvsa/validation.md) +
[syllabificatie](syllabificatie.md) op L-lyrics. C1–C4:
[contract-index §C\*](contract-index.md#canoniciteit-en-conversiegates-c).

## Inhoud en metadata

| Onderwerp                  | Regel                                                                                                                                                         |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Frontmatter / `@`-keywords | [Keywords](../specification-mvsa/keywords.md); brug naar NL-termen: [metadata-brug](../guides/metadata-brug.md)                                               |
| Encoding                   | UTF-8                                                                                                                                                         |
| Zoektekst YAML             | [zoektekst](zoektekst.md)                                                                                                                                     |
| Normalisatie               | Spelling/pitch + kolommen (ook `&` in melisma): [`mvsa normalize`](../reference/cli/mvsa.md#mvsa-normalize) + [mvsa-conversies](../plans/mvsa-conversions.md) |
| Kuiser                     | Authoring → canoniek (Q1–Q9: FM, `@`-blok, `#maat`, syllabify, normaalvorm): [kuiser.md](kuiser.md) · [`mvsa kuiser`](../reference/cli/mvsa.md#mvsa-kuiser)   |

## Syllabificatie

Soft `-` in L-tekst (recite tussen haakjes én cadens-brug `)-…`). Alleen de
zingtekst op L verandert; maat/herhaling, haakjes, ELMs/`&`, `[…]`-marks
(zoals `[//.]`), hard `=`, frontmatter/`zoektekst`, en commentaar (`#` én
HTML) blijven staan — zelfde “niet-lyrics sparen”-idee als
[`vsa syllabify`](../reference/cli/syllabify.md). Hub:
[syllabificatie](syllabificatie.md). Schrijfhulp:
[`mvsa syllabify`](../reference/cli/mvsa.md#mvsa-syllabify).

## Melisma en binding

| Id            | Regel                                                                                                                                                                     |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| K2 / L3 / S13 | Hyphen ≠ melisma; export volgt M5a/S13                                                                                                                                    |
| `&`-kolommen  | Canonieke layout: `&` op L en S/A/T/B in dezelfde kolom; spaties rond `&` semantisch neutraal ([syntax](../specification-mvsa/syntax.md#canonieke-kolomuitlijning-lsatb)) |
| Recite        | Print-collapse alleen op partituur-producten (S8); niet in authoring-tekst “wegschrijven”                                                                                 |

## Transliteratie

n.v.t. in `.mvsa` als tweede L-laag. Translit = apart product
([translit-svg](translit-svg.md)).

## Stemmen en partijen

Typisch L + S/A/T/B. De melodiestem staat in
[`@melodie`](../specification-mvsa/keywords.md#melodie); zonder dat keyword is
het **S**. Bij VSA→MVSA kiest `--melody` de stem (T2). Extractie naar `.vsa`:
[mvsa-vsa-contract](mvsa-vsa-contract.md) (E\*).

## Leesbaarheid

n.v.t. op de tekstbron. Producten: [`.mscz`](mscz.md), [mvsa-svg](mvsa-svg.md),
[score-ir](score-ir.md).

## Herkomst

n.v.t. voor het brontype. Afgeleiden: `{naam}.mvsa.products-meta.json` —
[products-meta](products-meta.md).

## Conversies

| Doel                                                     | CLI                                                               |
| -------------------------------------------------------- | ----------------------------------------------------------------- |
| Products                                                 | [`mvsa`](../reference/cli/mvsa.md) products / losse keys          |
| `.mxl` / `.mscz` / SVG / PDF / audio / lyrics / score-ir | `mvsa score-ir --musicxml` / `mscz` / `svg` / `pdf` / `mp3` / `text` / `score-ir` |
| → `.vsa`                                                 | `mvsa vsa` / products key `vsa` (E\*)                             |
| Score → `.mvsa`                                          | `mxl mvsa` / `mscz mvsa` — **werkbank** (zie hieronder)           |

## Validatie

[`mvsa validate`](../reference/cli/mvsa.md) + syllabify-checks op L.

| Code                        | Regel                                                                                                                                                                                                             |
| --------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `MVSA-RECITE-INTERIOR-ELM`  | Geen duur-/melisma-ELM (`_`, `~`, `.`, `&`, …) op lettergrepen **binnen** `(…)`; duur alleen ná `)` of als aparte L-positie erbuiten. Hub: [syntax — reciteertoon](../specification-mvsa/syntax.md#reciteertoon). |

---

## Score naar mvsa (type-specifiek)

!!! warning "Alleen voor de werkbank-fase"
    `mxl mvsa` / `mscz mvsa` zijn bedoeld als **bewerk-/startvorm** — van
    MuseScore/MusicXML naar bewerkbare `.mvsa`, daarna handmatig afmaken.
    Niet als kant-en-klare catalogusbron. Elk bestand krijgt na
    `# Imported: …` een ASCII-waarschuwingsbanner met checklist.

| Bron                          | Commando    | Default-uitvoer (zonder `-o`) |
| ----------------------------- | ----------- | ----------------------------- |
| `.mxl` / `.musicxml` / `.xml` | `mxl mvsa`  | `<bronnaam>.mvsa`             |
| `.mscz`                       | `mscz mvsa` | `<bronnaam>.mvsa`             |

Default: canonieke schrijfvorm, `--pitch ag-vsa`, `--octave-style @oct`
(relatieve a–g zoals `Bb` / `c+`, geen `Bb4`), `--section schets`.

Wat de import verder uit de partituur meeneemt:

- **Teksten** boven de balk (MuseScore StaffText/SystemText, MusicXML
  `<direction><words>`) worden `@tekst "..."` boven het systeem waarin ze
  staan; een tekst met meerdere regels geeft een `@tekst` per regel. Begint
  een regel met `...`, dan hoort hij bij de regel ervoor en komen ze samen in
  een `@tekst` (`"P: Laat ons eerbiedig staan ... om het heilig Offer"`);
  bij het tekenen splitst de tooling zo'n tekst weer op `...`.
  Een maat met tekst begint altijd een nieuw systeem.
- **Zelfde toon zonder boog** binnen een melisma wordt `=` (opnieuw
  aanslaan); met boog `-` (aanhouden). Zie
  [semantiek](../specification-mvsa/semantics.md#aanhouden-of-opnieuw-aanslaan).
- **Dubbele maatstrepen** (ook een slotstreep midden in het stuk) delen het
  stuk in genummerde secties: `@sectie s1`, `@sectie s2`, ... Elke sectie
  eindigt met `||`. Zonder dubbele maatstreep blijft het een sectie met de
  naam uit `--section` (default `schets`).
- **Meer dan twee stemmen op een balk** (akkoordnoten of extra MuseScore-stemmen):
  elke lijn wordt een stemregel, van hoog naar laag: boven `S`, `A`, `A2`
  (vier: `S`, `S2`, `A`, `A2`), onder `B` of `T`, `B` (drie: `T`, `B`, `B2`).
- **Tempo** (alleen uit `.mscz`): het begintempo van de partituur; zonder
  tempo-aanduiding `120`, zoals MuseScore afspeelt. Latere tempowisselingen
  komen nog niet mee.
- **Notenlengtes** van A/T/B worden op tijd uitgelijnd tegen de sopraan:
  elk `&`-slot krijgt de toon die op dat moment klinkt. Wisselt een
  onderstem midden in een sopraan-slot, dan worden alle stemmen op dezelfde
  tijdstippen gesplitst (alleen als die lengtes in mvsa schrijfbaar zijn;
  anders de oude, gewogen verdeling).
Met `--octave-style none` krijg je wetenschappelijke absolute hoogtes
(`Bb4`); dat mag niet samen met `--pitch doremi`. Zie
[mvsa-conversions](../plans/mvsa-conversions.md).
Man-pagina’s: [`mxl mvsa`](../reference/cli/mxl.md) ·
[`mscz mvsa`](../reference/cli/mscz.md). Controle:
[`mscz compare`](../reference/cli/mscz.md#mscz-compare).

## Canonieke maatnummers (type-specifiek)

Elke **koormaat** heeft in alle vormen waar een maatnummer zichtbaar is
(MuseScore/`.mscz`, MusicXML `@number`, import-commentaar `#maat N`,
partituur-PDF) **hetzelfde nummer**.

| Regel        | Toelichting                                                                                      |
| ------------ | ------------------------------------------------------------------------------------------------ |
| Bron         | Maatnummer = MuseScore-partituur / MusicXML `measure@number` van de koormaat                     |
| `#maat N`    | `N` = canonieke nummer van de eerste koormaat in het LSATB-systeem                               |
| Pauzematen   | Coria `[PAUZE]` → afgeleid `Np`; verschuift volgende koormaten **niet**                          |
| Score → mvsa | Geen `[PAUZE]`-maten in authoring-schets                                                         |
| Soft-wrap    | Mag afwijken van MuseScore-systeemovergangen; nummer per maat is gedeeld                         |
| Kuiser (Q3)  | Per LSATB-systeem precies één `#maat N`; opruimen oude `#maat`/`# maat` — [kuiser.md](kuiser.md) |

## Kuiser (type-specifiek)

Authoring-opkuis naar canonieke `.mvsa`: checklist **Q1–Q9** in
[kuiser.md](kuiser.md) (frontmatter, `@`-blok met tempo-fingerprint
131/181, `#maat`, syllabificatie + dictionary, daarna normaalvorm).
CLI: [`mvsa kuiser`](../reference/cli/mvsa.md#mvsa-kuiser).

## Typische commando’s

```cmd
cd /d C:\Git\orthodox-ronl\VSA-tooling
scripts\mvsa.cmd validate examples\mvsa
scripts\mvsa.cmd mxl examples\mvsa\alleluia-toon-8.mvsa -o generated\alleluia.mxl
scripts\mvsa.cmd mscz examples\mvsa\alleluia-toon-8.mvsa -o generated\alleluia.mscz
scripts\mvsa.cmd pdf examples\mvsa\alleluia-toon-8.mvsa -o generated\alleluia.pdf --keep-mscz generated\alleluia.mscz
scripts\mvsa.cmd svg examples\mvsa\alleluia-toon-8.mvsa -o generated\alleluia.mvsa.svg
scripts\mvsa.cmd normalize examples\mvsa\alleluia-toon-8.mvsa --pitch a-g -o generated\alleluia.ag.mvsa
```

## Zie ook

- [Formaten & CLI — overzicht](index.md)
- [`.mscz`](mscz.md) · [`.mxl`](mxl.md) · [`.vsa`](vsa.md)
