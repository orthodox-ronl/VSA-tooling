# Afspeelpartituur (AP-reeks)

**Contract-id:** AP1–AP3.
Canonieke hub voor de notenbalk die de oefenspeler van de bibliotheek toont
terwijl een stuk klinkt. Overzicht: [contract-index](contract-index.md).
De tekening zelf volgt [eigen-partituur-svg](eigen-partituur-svg.md) (O1–O41);
deze hub regelt alleen wat **extra** geldt voor de afspeelpartituur.

## Wat is de afspeelpartituur

De afspeelpartituur is de notenbalk in de oefenspeler (`/oefenspeler/`, ook
de knop Oefenspeler bij een `::: vsa`-blok). Er zijn twee bronnen en **beide**
moeten aan AP1–AP3 voldoen:

| Bron                | Wat                                                                                                                                    | Gemaakt door                                                          |
| ------------------- | -------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------- |
| Plaatje van de site | `*.oefen.svg`: de SVG van de eigen muziekrenderer met **een noot per lettergreep** (`recite_per_lettergreep=True`, uitzondering op S8) | VSA-tooling (tekenen), bibliotheek (`static/oefenspeler/*`, kleuren)  |
| Terugval            | Wat de speler zelf tekent als dat plaatje ontbreekt                                                                                    | bibliotheek (`static/oefenspeler/notenbalk.js`)                       |

Alle opmaakregels O1–O41 gelden onverkort voor het plaatje (zie de uitzondering
oefenspeler in [eigen-partituur-svg](eigen-partituur-svg.md#recite-s8)).

## Regels

| Id      | Regel                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| ------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **AP1** | **Alles van een stem heeft de kleur van die stem.** Kop, punt, voorteken, stok, **balk** (`line.beam`, ook de balken die achtste noten verbinden), **melismaboog** (`path.melisma-slur`) en **binding** (`path.tie`) krijgen dezelfde kleur als de noten van die stem: de eigen stem in de eigen kleur, de andere stemmen grijs. Een boog of balk is nooit zwart omdat een kleurregel hem vergat. Bogen en balken overspannen meerdere noten en houden de basiskleur van hun stem; ze kleuren niet mee met "klinkt nu" (dat geldt alleen voor kop, stok en tekst van die ene noot). **Tooling-kant:** elk van deze elementen draagt `data-voice`; **speler-kant:** de kleurregels in `speler.css` dekken al deze elementen.             |
| **AP2** | **Lettergreepstreepje voor een lettergreep midden of aan het eind van een woord.** Staat een lettergreep (`syllabic` = `middle` of `end`) op een noot die geen eerste lettergreep van het woord is, dan staat er een streepje (`class="hyphen"`, L3/K4, plaatsing O1) tussen die lettergreep en de lettergreep ervoor. Dat geldt ook wanneer die lettergreep **het begin van een recite** is, ook wanneer de vorige lettergreep in de vorige maat of in het vorige systeem staat (dan staat het streepje direct na die vorige lettergreep, O1). Geen streepje bij een eerste lettergreep, en geen streepje waar een melisma-extender hoort (O19). In de terugval krijgt elke `begin`- en `middle`-lettergreep het streepje achter zich. |
| **AP3** | **Eenstemmig is een notenbalk.** Kiest de zanger "mijn stem" (eenstemmig), dan toont de afspeelpartituur per systeem **precies één notenbalk** met alleen de eigen stem. De notenbalken van de stemmen die niet gekozen zijn, **verdwijnen** (niet: balk blijft staan met verborgen noten) en het systeem krimpt mee. Voor een stuk dat uit één stem bestaat is dit vanzelf zo (`_eenstemmig` in de muziekrenderer). Maten, maatstrepen, tekst en markering blijven kloppen met de overgebleven balk.                                                                                                                                                                                                                                   |

Kleuren (eigen stem, andere stemmen, klinkt nu) staan **alleen** in
`static/oefenspeler/speler.css` van de bibliotheek. Dit contract noemt geen
kleurcodes; het eist dat elk onderdeel van een stem dezelfde kleurregel volgt
als de noten van die stem.

## Naleving (gates)

Een regel is pas af als er een test is die faalt wanneer hij kwijtraakt.

| Id  | Test (waar)                                                                                                                                         | Status                                                                  |
| --- | --------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| AP1 | `tests/test_afspeelpartituur_contract.py::test_ap1_*` (VSA-tooling): `data-voice` op alle bogen en balken                                           | Af                                                                      |
| AP1 | `tests/oefenspeler-afspeelpartituur.test.mjs` (bibliotheek): `speler.css` en `notenbalk-svg.js` dekken bogen, bindingen, balken en stokken per stem | Af                                                                      |
| AP2 | `tests/test_afspeelpartituur_contract.py::test_ap2_*` (VSA-tooling): streepje voor elke middel-/eind-lettergreep, plaat per lettergreep             | Af voor het plaatje; terugval en `.vsa`-route nog niet gemeten          |
| AP3 | `tests/ui/test_afspeelpartituur.py` (bibliotheek): per stem een balk, tweede balk weg, systemen schuiven omhoog                                     | Af (browser-uitvoering, geen extra bestanden)                           |

## Open

- **AP3, besluit.** Riek koos (22-12-2026) voor uitvoering in de browser: de speler haalt
  bij "mijn stem" de andere balk weg en schuift de systemen omhoog (`eenBalk` in
  `static/oefenspeler/notenbalk-svg.js`). Geen extra plaatjes op `gh-pages`. Riek kijkt
  hoe het eruitziet; dit contract blijft het doel (precies een balk), de manier mag veranderen.
- **AP2, niet te reproduceren.** In het huidige plaatje (185 stukken in de
  bibliotheek, per lettergreep én samengevouwen) ontbreekt geen streepje; ook Riek
  zag het niet meer (22-12-2026). De test blijft staan. Meldt het zich weer, leg dan
  het stuk vast en ga na of het in de terugval, de `.vsa`-route of de vertaalde laag zit.

## Wijzigen

Wijzig een AP-regel alleen hier. In `eigen-partituur-svg.md`, de handleiding en
de speler-documentatie alleen linken ([contract-index](contract-index.md)
§Nieuwe regel).
