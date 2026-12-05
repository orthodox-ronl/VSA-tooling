# Eigen partituur-SVG (O-reeks)

**Contract-id:** O1–O25 (opmaak).  
Canonieke hub voor `mvsa svg --engine eigen` (Score-IR → eigen schilder).  
Overzicht: [contract-index](contract-index.md). Samenvatting op
[mvsa-svg](mvsa-svg.md) §Leesbaarheid. Achtergrond en drie beelden:
[plan eigen-partituur-svg](../plans/eigen-partituur-svg.md).

Letter **E\*** is voorbehouden aan [mvsa-vsa-contract](mvsa-vsa-contract.md);
**O\*** = opmaak van deze schilder.

## Identiteit

| Veld     | Waarde                                                                 |
| -------- | ---------------------------------------------------------------------- |
| Extensie | `.svg` (sibling, bijv. `{bron}.mvsa.eigen-vsa-notes.svg`)              |
| Rol      | Optioneel afgeleid beeld; **geen** standaardproduct / products-meta    |
| Sibling  | via `mvsa svg --engine eigen` (+ `--view`)                             |
| Wanneer  | Experimenteel / demo naast MuseScore- en OSMD-SVG                      |

Drie beelden van dezelfde Score-IR (`--view`):

| Beeld        | Wat de lezer ziet                                      |
| ------------ | ------------------------------------------------------ |
| `notes`      | Partituur zonder VSA-strepen                           |
| `vsa-notes`  | Partituur mét EHM/ELM van de melodiestem               |
| `vsa`        | Kale VSA: lettergrepen en strepen, geen notenbalk      |

## Canoniciteit

Canoniek voor dit kanaal = voldoet aan O1–O25 hieronder plus de
toepasselijke checklistregels die de schilder deelt met partituur-SVG
(L3/K4 soft hyphen, S13 melisma/extender, S1 ties, S18/S10 systeembegin,
K2 Leland-glyphs, …). C1–C4:
[contract-index §C\*](contract-index.md#canoniciteit-en-conversiegates-c).
Nog **geen** standaardproduct in `{straat} products`.

## Inhoud en metadata

Geen frontmatter in de SVG. Titel uit Score-IR `meta.title` in `<title>`.
Font zangtekst: Source Sans 3 (L2); letterhoogte ≈ 2,6 × balkstap.

## Syllabificatie

Soft hyphen (`class="hyphen"`) volgens L3/K4 (hyphen ≠ melisma). Plaatsing:
**O1**. Verlengstreep vs koppelteken in het woord: **O19**.

## Melisma en binding

Melisma-slur en S13-extender op de partituur; plaatsing slur **O18**, vorm en ties **O25**,
extender alleen woord-eind **O19**. Same-pitch hold → tie (S13/M5a), geen
slur. In `vsa-notes` blijven melismabogen van alt en tenor standaard weg
(alleen melodiestem + bas), zodat de strepen leesbaar blijven.

## Transliteratie

`--translit`: tweede lyric-laag in hetzelfde SVG (schrift `latn` /
`cyrl`). Geen vierde beeld — zie
[kerkslavisch-transliteratie §5a](../plans/kerkslavisch-transliteratie.md#5a-besluiten-productmodel-nu).

## Stemmen en partijen

SATB-partituur. EHM/ELM volgen de **melodiestem**
(`meta.melodie` / `@melodie`, default `S`) — zie
[keywords `@melodie`](../specification-mvsa/keywords.md#melodie).

## Leesbaarheid

Horizontale en verticale opmaak: checklist O1–O25 hieronder. Kort:

- Soft hyphen midden tussen glyph-randen (O1); maatvulling O2–O4, O6, O8,
  O12, O16–O17.
- Lijndiktes O23; balkhoogte O24; boogvorm en ties O25; stoklengte O21;
  tekstbreedte O22.
- Unisono én seconde O11; lettergreep-randen O10; voortekening O5/O9/O17.
- VSA-beelden: EHM vast 1,5× kop (O15); ELM variabel (O13); vrije
  EHM/ELM-strook stuk-breed (O14); oker EHM / rode ELM.
- Systeembegin: Leland-haak + maatnummer (S18/S10); slotstreep S9.

Kale `.vsa`-SVG ([vsa-svg](vsa-svg.md)) blijft ongemoeid door O13–O15.

## Herkomst

`--engine eigen` schrijft **geen** products-meta. MuseScore/OSMD-SVG wel
via [products-meta](products-meta.md) key `svg`.

## Conversies

| Bron                 | CLI                                                                 |
| -------------------- | ------------------------------------------------------------------- |
| `.mvsa` → Score-IR → | [`mvsa svg --engine eigen`](../reference/cli/mvsa.md#mvsa-svg)      |

Bron moet Score-IR kunnen leveren (C3 via de gewone keten). Doel is geen
standaardproduct.

## Validatie

Regressie: `tests/test_eigen_svg.py` (testnamen `test_o…` noemen het
regel-id). Visueel steekproef op Hemelum-/Alleluia-fixtures.

## Opmaakchecklist (O1–O25)

Geldt voor `mvsa svg --engine eigen`. Soft hyphen blijft L3/K4 (welk
streepje); O\* regelt plaatsing en maatvulling.

| Id      | Regel                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| ------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **O1**  | Soft hyphen (`class="hyphen"`) staat **in het midden van de witruimte tussen de glyph-randen** van de twee lettergrepen (niet het midden van de ankerpunten/`x`). Als de linker greep een S13-extender heeft: midden tussen **einde van die streep** en de glyph-rand van de volgende greep. (Met **O19** komt hyphen-ná-extender binnen één woord niet voor.)                                                                                                              |
| **O2**  | Als een maat breder is dan nodig voor noten+lyrics (bijv. door `@tekst`/cue), **verdelen** noten en bijbehorende lyrics die beschikbare breedte; ze blijven niet links opeengepakt.                                                                                                                                                                                                                                                                                         |
| **O3**  | Tussen maatstreep en eerste/laatste **inkt** zit altijd zichtbare witruimte (kop, stok, punt, voorteken, lettergreep, EHM/ELM) — ook ná O4-rek tot vaste systeembreedte. Elke noot (ook zonder lyric) blijft in haar eigen maat met dat O6-wit; geen kop op of voorbij de streep.                                                                                                                                                                                      |
| **O4**  | Systemen op één plaat hebben dezelfde regelbreedte (inhoudbreedte van het blad), **inclusief het laatste** (S7/L5 `lastSystemFill`).                                                                                                                                                                                                                                                                                                                                        |
| **O5**  | Voortekening (kruisen/mollen) staat **gecentreerd** tussen de rechterrand van de sleutel en de (al dan niet getekende) eerste maatstreep van het systeem. Altijd witruimte sleutel↔setje en setje↔maatstreep; genoeg ruimte voor het hele setje.                                                                                                                                                                                                                            |
| **O6**  | Per **maatstreep**: L = afstand verste rechterinkt vóór de streep → streep; R = streep → meest linkse inkt erna (alle stemmen, lyrics, EHM/ELM, punten, voortekens; **geen** bogen/ties/verlengstrepen). Eis: **L = R** (tol. 1), ≈ **helft** van de gewone nootafstand in dat systeem. Eerst deze maten vastzetten, daarna surplus over de noten. Laatste streep van een systeem: zelfde L; systeembegin blijft O17. |
| **O7**  | `@tekst` (cue) boven de balk: de **baseline** van de onderste regel ligt op de denkbeeldige 6e balklijn (één spatium boven de bovenste zichtbare lijn).                                                                                                                                                                                                                                                                                                                     |
| **O8**  | Systeemafbreuk alleen **tussen complete maten**. Geen knip midden in een maat. Past een maat niet meer op de regel, dan begint die maat op het volgende systeem; is die ene maat breder dan `--system-width`, dan is dat systeem zo breed als die maat.                                                                                                                                                                                                                     |
| **O9**  | Een mol of kruis vóór een noot mag dicht op de eigen nootkop; tussen de **voorafgaande** noot en dat teken blijft zichtbare witruimte (zelfde idee als O5 voor het setje aan systeembegin).                                                                                                                                                                                                                                                                                 |
| **O10** | Opeenvolgende lettergrepen houden zichtbare witruimte tussen hun **glyph-randen** (`LYRIC_GAP`), ook ná O6. Gelijke nootverdeling mag tekst niet aan elkaar plakken (mscz-leesbaarheid reviewpunt 2 / P3a).                                                                                                                                                                                                                                                                 |
| **O11** | Unisono op één balk: **gedeelde kop** alleen bij gelijke kopvorm én stippen. Bij verschillende notenwaarde staan de koppen (vrijwel) volledig naast elkaar; stippen blijven vrij zichtbaar; de kolom is breed genoeg voor offset + stip. **Seconde** (S/A of T/B op hetzelfde tijdstip, diatonische afstand 1): de bovenste stem (S/T, stok omhoog) blijft op de kolomas; de onderste (A/B, stok omlaag) schuift naar rechts zodat de kopcontouren niet overlappen en de stokken bijna in het verlengde staan. Hele noten (zonder stok) ook volledig leesbaar naast elkaar. De **kopverschuiving hangt alleen van de kopbreedtes af**, nooit van punten. Punten van een seconde-paar staan in **één verticale kolom** rechts van de meest rechtse kop, elk op een eigen hoogte (nooit samenvallend). Lyrics en EHM/ELM blijven op de kolomas; kolombreedte (O12), wit bij maatstrepen (O6) en bogen houden rekening met de verschoven kop én die puntkolom. |
| **O12** | Horizontale minima per nootkolom: duur (+ stip) en voorteken; lyrics en (in `vsa-notes`/`vsa`) EHM/ELM-breedte stellen daarnaast een minimum. Tussen naburige inkt blijft zichtbaar wit (`SIGN_GAP`). Surplusbreedte gaat **gelijk** over alle intervallen (ook melismanoten).                                                                                                                                                                                              |
| **O13** | Alleen eigen schilder: **ELM-breedte variabel** (rendering.md §Rendering van ELMs). `_` en `__` zijn **volle** strepen (één resp. twee boven elkaar) met **dezelfde** breedte in dezelfde situatie: volgt de lettergreep, geklemd **1,25×–2,4×** zwarte nootkop; zonder greep **1,5×**, bij krapte tot **1,25×**. Alleen het deel uit een punt is **half**: tweede streep in `_.`, en `-.` / `~.`. Geen halve streep mag even lang of langer zijn dan de kortste volle. Wit tussen naburige strepen (`SIGN_GAP`). **EHM niet variabel** (O15). Kale `.vsa`-SVG ongemoeid. |
| **O14** | In `vsa-notes`/`vsa`: **vrije EHM- en ELM-strook** — geen overlap met stokken, koppen, punten, bogen **of de tekst-bbox**. Hele EHM-stapel **boven** de bovenkant van de lettergreep en onder alle inkt van de bovenbalk; ELM **onder** de onderkant van de lettergreep en boven alle inkt van de onderbalk (ook bij `/5` en `\\5`). Gestapelde EHM (2–5): wit tussen strepen ≥ **2× streepdikte**. Strookhoogte = hoogste stapel **in het hele stuk**, **gelijk in elk systeem**. Sprongen groter dan 5 → één streep + cijfer. |
| **O15** | Default **EHM**-breedte (x-projectie) = **1,5×** zwarte nootkop (`DEFAULT_VSA_WIDTH`); geen vaste pt-waarde. Kale `.vsa`-SVG ongemoeid.                                                                                                                                                                                                                                                                                                                                     |
| **O16** | Binnen elk segment tot `@nieuw-systeem`: maten zo verdelen dat (1) zo min mogelijk **één-maat-systemen**, (2) daarna zo gelijk mogelijke vulgraad, (3) daarna zo weinig mogelijk systemen. O8 blijft. Gelijke systeembreedte (O4) blijft.                                                                                                                                                                                                                                   |
| **O17** | Systeembegin: de **linkerrand van de eerste nootkop** staat **2,5 SP** na de voortekening (zonder voortekening: na de sleutel), in elk systeem **vast**; die spleet rekt niet mee met surplusbreedte (O2/O4/O12). Lettergreep en EHM/ELM mogen daarvóór uitsteken, maar niet voorbij de linkerrand van de voortekening; dan schuift de noot naar rechts. Een eigen voorteken van de eerste noot houdt wit (O9). De onderlinge nootafstand in de eerste maat verandert hierdoor niet; de systeemindeling (O16) rekent met de smallere eerste maat. Een herhaal- of zware beginstreep houdt haar eigen ruimte. O5 blijft. |
| **O18** | **Melisma-slurs** aan de **stokzijde**: begin en eind **0,5 SP binnen** het stokuiteinde en **0,35 SP** naast de stok (begin rechts, eind links); vrij van tussenstokken. Zonder stok: **1,39 SP** boven of onder het nootcentrum.                                                                                                                                                                                                                                          |
| **O19** | Lyrics: binnen een woord bij melisma alleen **koppelteken(s)**; **verlengstreep** alleen ná de laatste lettergreep van het woord. Bouwt op L3/K4 en O1.                                                                                                                                                                                                                                                                                                                     |
| **O20** | **Verticale ruimte** op werkelijke inkt (kop, stok, punt, voorteken, hulplijn, boog, EHM, lyrics incl. stok-/staartletters, ELM), in spatium (`SP`). Meet op de **buitenranden van de inkt** (lijndikte meegerekend), ook op stokuiteinden. Wit **laagste inkt bovenbalk → EHM-strook** = wit **ELM-strook → hoogste inkt onderbalk**: streef **0,75 SP** (tolerantie 1 eenheid). EHM–tekst en tekst–ELM even krap, zonder overlap. De krapste plek in het **hele stuk** bepaalt de balkafstand; die is in **elk systeem gelijk** (O14 blijft). Beeld `notes`: geen lege EHM/ELM-strook reserveren. Wit tussen systemen op werkelijke inkt, minimaal **1,5 SP**. |
| **O21** | **Alt- en tenorstokken** zijn minimaal **2,5 SP** lang. Tekst of EHM/ELM-strook mag die stokken niet inkorten; in dat geval wordt de balkafstand groter. **Sopraan- en basstokken blijven ongewijzigd**. |
| **O22** | **Tekstbreedte** gebruikt de echte Source Sans 3 advance-widths (weight 400), uit een versieerde tabel in de repo; geen `len × factor`-schatting. O6/O12-regressietests meten onafhankelijk met dezelfde fontdata, niet via de schilderfunctie `_text_width`. |
| **O23** | **Lijndiktes** als in het MuseScore-product: maatstreep **0,18 SP** (slotstreep dik **0,50 SP**, tussenwit **0,37 SP**); hulplijn **0,16 SP** dik en **0,33 SP** buiten de kop aan beide kanten; melismaboog en tie **0,29 SP** zichtbaar in het midden (vulling 0,24 plus omtrek 0,05, zodat de spitsen op papier zichtbaar blijven). Een dubbele maatstreep eindigt op haar buitenrand; de slotstreep sluit dus gelijk met de balklijnen. Balklijnen (0,11 SP) en stokken ongewijzigd.   |
| **O24** | **Balkhoogte:** de verhouding balkhoogte (4 SP) / lengte van de balklijnen is die van het MuseScore-product (**0,0389**). De standaard regelbreedte is daarom **1270** tekening-eenheden; alle onderdelen (koppen, tekst, tekens) schalen mee.                                                                                                                                                                                                                                             |
| **O25** | **Boogvorm en ties** als in het MuseScore-product: kubische boog, aan de einden sterker gekromd dan in het midden (schouder 0,25 van de spanwijdte bij korte tot 0,15 bij lange slurs, ties 0,20); de hoogte groeit met de spanwijdte, ties vlakker dan slurs. Ties beginnen en eindigen **0,74 SP** boven of onder het nootcentrum, en naast een stok aan dezelfde kant. Delen een slur en een tie een begin- of eindnoot, dan ligt de langste (de slur) verder naar buiten.              |

### VSA-strepen (beelden `vsa` / `vsa-notes`)

- Hoogte van de melodiestem (`meta.melodie`, default `S`), niet vier rijen.
- Kale `-` blijft weg; alleen in melisma dat ook stijgt of daalt.
- Onderstreping op de nootpositie waar de bron `_` / `__` heeft.
- EHM in oker (`#b86e00`); ELM rood.
- De strepen vervangen de S13-extender niet.

## Niet in deze hub

- Standaardproduct MuseScore/OSMD-SVG — [mvsa-svg](mvsa-svg.md).
- Fase-planning en open punten — [plan](../plans/eigen-partituur-svg.md).
- Bibliotheek UI / welk beeld een pagina opent — bibliotheek-site.
