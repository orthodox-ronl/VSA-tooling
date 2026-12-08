# Eigen partituur-SVG — werkplan

| Veld            | Waarde                                                                                                                                                          |
| --------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Status**      | werkplan; **niet normatief**. Fase 4 is besloten (2026-12-06): **doorgaan**. De muziekrenderer vervangt OSMD; OSMD is uit tooling verwijderd, de site volgt in fase 5. |
| **Doel**        | Vastleggen hoe een eigen tekening uit Score-IR de keuzes van MuseScore (en eerder OSMD) kan overnemen, en wanneer die tekening het schermpad mag worden                  |
| **Bewijs**      | Spike op [pull request 75](https://github.com/orthodox-ronl/VSA-tooling/pull/75): Alleluia toon 8, Alleluia toon 2, vredeslitanie (1a)                          |
| **Eigenaar**    | Tekening en contracten: [VSA-tooling](@bron). Inbedden op de site: bibliotheek. Samenstelling en colofon: bibliotheek, niet deze tekening                       |
| **Gerelateerd** | [contract-index](../formats/contract-index.md), [kale-muziek §4](kale-muziek-svg-en-uitgaven.md), [partituur-ir](partituur-ir.md), [CoriB](corib-mvp.md)        |

**Besluit fase 4 (2026-12-06):** de eigen muziekrenderer vervangt OSMD als
schermpad. `mvsa svg --engine osmd`, `scripts/osmd-svg` en het
OSMD-plan voor S8 zijn uit VSA-tooling verwijderd; de S8-eis is
overgenomen in [eigen-partituur-svg](../formats/eigen-partituur-svg.md)
§Recite. MuseScore blijft het pad voor bewerken en voor de afdruk.
De tekst hieronder is het oorspronkelijke werkplan; waar «OSMD» staat,
is dat de toestand vóór dit besluit.

---

## 0. Antwoord eerst

De spike liet zien dat Score-IR al de bedoelde partituurvorm bevat
(twee balken, recite, melisma, VSA van de sopraan). De eerste
tekening oogde nog als een schets; dat zat in de verf, niet in het model.
Met Bravura-contouren voor de noten en een echte accolade wordt het
beeld herkenbaar als partituur.
Dat pad is kansrijker dan OSMD blijven bijsturen, omdat OSMD de
afspraken niet zelf tekent: elke afspraak wordt een omweg via MusicXML
en een aanpassing achteraf.

De tekening die hieruit moet groeien, leest dezelfde Score-IR als OSMD
nu indirect leest. Alle keuzes die voor MuseScore en voor OSMD al
vastliggen, moeten in die tekening terecht kunnen. Nieuwe smaak
(pixelgelijk aan MuseScore, een tweede notenbalkmodel, OSMD nu
uitschakelen) hoort er niet bij.

Het lettertype voor zangtekst, cues en woorden is **Source Sans 3**,
gewicht 400, in de maten van MuseScore (checklist S7, leesbaarheid L2:
bij standaard spatium 13 pt / 12 pt; optisch ≈ 2,6 × spatium). De eigen
muziekrenderer houdt die verhouding aan (keuze B: `SP=12`, letters ≈ 23/22 pt).
De bestanden liggen in
`assets/fonts/source-sans-3/`. De spike zette DejaVu Sans. DejaVu wordt
niet het productlettertype. Of een zwaarder gewicht later prettiger
leest, blijft open; de tekening volgt MuseScore tot dat opnieuw
bekeken wordt.

Een tropaar (en elk ander stuk) moet in meer dan één beeld op het
scherm kunnen. De pagina-Markdown zet het startbeeld. De lezer wisselt
in de UI. De tekening kiest dat beeld niet zelf. Zie §4.

---

## 1. Wat de spike al liet zien

De spike staat in `examples/spikes/score-ir-svg/` op de branch van
pull request 75. Drie stukken, elk als één SVG:

| Stuk                         | Bron                                                         | Wat het beeld raakt                                      |
| ---------------------------- | ------------------------------------------------------------ | -------------------------------------------------------- |
| Alleluia toon 8              | `examples/bug-cases/corib/alleluia-toon-8.mvsa`              | Recite, melisma «lu», C5 boven de alt-G, dubbele streep  |
| Alleluia toon 2              | `examples/bug-cases/corib/alleluia-toon-2.mvsa`              | Liggende VSA-streep binnen een melisma (`-&/`)           |
| Vredeslitanie (1a)           | `examples/mvsa/1a-vredeslitanie.mvsa`                        | Enkele streep, herhaling, dubbele streep, cues           |

Wat op die platen al op een partituur lijkt: notenkoppen, sleutels,
voortekens, stokrichting, de stokloze `||O||`, de accolade, de
maatstrepen en de herhaalpuntjes.

Wat op de spike nog een schets was: de bogen zijn eenvoudige krommen,
de afstand tussen noten is grof, er was één systeem per stuk (ook waar
de bron `@nieuw-systeem` zet), en de zangtekst was nog niet Source Sans 3.
De muziekrenderer in `src/vsa/eigen_svg.py` zet Source Sans 3 (gewicht 400,
ingebed vanuit `assets/fonts/source-sans-3/`), een nieuw systeem waar
Score-IR `newSystem` zet, de S13-extender, een volta-haak over het
slot, bundels op achtsten en korter (balkdikte 0,5 spatium), en één
melismaboog van de eerste stok naar de laatste. Maten plakken aan
elkaar tot de regel vol is of `@nieuw-systeem` zegt. Tussen
lettergrepen blijft een klein gat, zodat ze niet op elkaar vallen.
VSA-strepen staan op één em boven de tekst, zoals de kale VSA.
Een regel die langer is dan `--system-width` (default 1200) breekt af
tussen complete maten (O8); nooit midden in een maat.
Het koppelteken in «ont-ferm» volgt het woordstreepje in de bron
(`syllabic` begin/end), ook als die lettergreep één noot is.

Het SVG heeft een viewBox en de eigen breedte. Een pagina mag het
verkleinen (`max-width: 100%`); het rekt niet uit. Een regel die langer
is dan de regelbreedte breekt af. Een venster dat ná het tekenen nog
smaller wordt, verkleint de plaat. Opnieuw tekenen op die breedte is
`--system-width`. Zie §7 en §8.

---

## 2. Uitgangspunt

Eén bedoelde partituurvorm. Drie manieren om die vorm uit te voeren:

```text
.mvsa / .vsa / .mscz
        │
        ▼
    Score-IR          ← de bedoelde vorm (al de contracten S8, S13, …)
        │
        ├── MusicXML uit Score-IR (from-ir)       (Inzet-knop)
        ├── MuseScore (mscz, svg, pdf)            (bewerken en afdruk)
        └── eigen muziekrenderer → SVG                  (scherm)
```

Score-IR is het JSON-tussenmodel. De muziekrenderer leest dat model.
De muziekrenderer leest geen MusicXML en geen MuseScore-bestand.
Daardoor hoeft een afspraak niet nog eens door OSMD of door MuseScore
heen voordat het beeld klopt. (OSMD is vervallen.)

De contracten blijven in de hubs van de
[contract-index](../formats/contract-index.md).
Dit werkplan herhaalt de regels niet. Een testrun noemt het contract-id
(bijvoorbeeld checklist S8) en wijst naar de hub.

---

## 3. Keuzes die mee moeten

Elke rij is een keuze die voor MuseScore of voor OSMD al gemaakt is.
De kolom «Spike» zegt of pull request 75 die keuze al tekende.
«Fase» wijst naar §7. De muziekrenderer in `src/vsa/eigen_svg.py` dekt de
fase-2-rijen die `tests/test_eigen_svg.py` vastzet: drie beelden,
Source Sans 3, stokrichting, recite, extender, herhaling, cues,
maatnummer, `@nieuw-systeem`, en de woorden Segno / Fine / D.S.
Een volledige volta-haak is dat nog niet: de muziekrenderer zet het
voltanummer en een kort streepje. Checklist S20 blijft daarmee open.

### 3.1 Bladbeeld

| Id              | Keuze                                                                 | Spike                 | Fase |
| --------------- | --------------------------------------------------------------------- | --------------------- | ---- |
| Checklist S2    | Twee balken: sopraan+alt (G-sleutel) en tenor+bas (F-sleutel)         | ja                    | 2    |
| Checklist S3    | Geen partijnamen op de balken                                         | ja (geen namen gezet) | 2    |
| Checklist S4    | Stok sopraan en tenor omhoog, alt en bas omlaag                       | ja                    | 2    |
| Checklist S5    | Zangtekst één keer, tussen de balken                                  | ja                    | 2    |
| Leesbaarheid M4 | Geen lege derde balk                                                  | ja                    | 2    |
| Checklist S1    | Kern K1–K7 gelijk aan de betekenis van de noten                       | deels                 | 2    |

### 3.2 Lettertype en maten van de tekst

| Id                            | Keuze                                                                 | Spike                         | Fase |
| ----------------------------- | --------------------------------------------------------------------- | ----------------------------- | ---- |
| Checklist S7, leesbaarheid L2 | Zangtekst Source Sans 3, 13 pt, gecentreerd op de nootkop             | nee (DejaVu, vette 22 px)     | 2    |
| Leesbaarheid L2               | Cues Source Sans 3, 12 pt                                             | nee (DejaVu 13 px)            | 2    |
| Checklist S7                  | Woordtekst Source Sans 3, 12 pt; titel 18 pt waar een titel móet      | n.v.t. op kale muziek         | 5    |
| CLI                           | `--lyrics-font` / `--cue-font` mogen het lettertype overschrijven     | nee                           | 3    |

De bestanden staan al in de repo:
`assets/fonts/source-sans-3/` (WOFF2, SIL Open Font License via Fontsource).
De muziekrenderer gebruikt die bestanden, niet een lettertype dat toevallig
op de pc van de beheerder staat. Anders valt de zangtekst terug op
een ander gezicht, zoals bij MuseScore gebeurt wanneer Source Sans 3
niet geïnstalleerd is (schermeis O6).

Muziektekens (koppen, sleutels, voortekens, vlaggen, punten,
herhaalpunten, systeemhaak) komen uit **Leland** (SMuFL, SIL OFL;
`assets/fonts/leland/`). Dat zijn contouren in het SVG, geen font op
de pc. Maatnummers: **Edwin Italic** (OFL, embedded). Zangtekst: Source
Sans 3. Alle gebruikte muziekglyphs in `bravura_glyphs.py` zijn Leland
(zelfde staff-space 250). Een gewone maatstreep, een dubbele streep en
een slotstreep blijven lijnen.

### 3.3 Recite, melisma, strepen

| Id                                                 | Keuze                                                                                                                                                                                                                   | Spike                                                                      | Fase |
| -------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------- | ---- |
| Checklist S8, leesbaarheid R2–R6                   | Lange recite: randnoten, stokloze `\|\|O\|\|`, overige middenlettergrepen alleen als tekst                                                                                                                              | ja op de twee alleluia's                                                   | 2    |
| Checklist S8                                       | Geen breve als niet élke klinkende stem de recite deelt                                                                                                                                                                 | niet apart getest                                                          | 2    |
| Checklist S9, S16, leesbaarheid M6, M9, M10        | Enkele streep, dubbele streep, slotstreep, herhaling met puntjes, geen lege maat vóór `\|:`                                                                                                                             | litanie: enkel, herhaling, dubbel                                          | 2    |
| Checklist S13, leesbaarheid L4, leesbaarheid S2–S4 | Lyric op de eerste noot, extender ná die lettergreep, slur alleen over de noten die van toon wisselen; gevulde boog (spits, midden ~0,2 sp), vrij van kop/stok/tussenstokken; tie dichter bij de kop dan de melismaboog | gevulde boog + stokvrij + tie-scheiding; extender aanwezig                 | 2    |
| Leesbaarheid R4                                    | Geen extender en geen fraseslur onder de recite                                                                                                                                                                         | ja (geen extender gezet)                                                   | 2    |
| Leesbaarheid R7                                    | Same-pitch melisma al compact in Score-IR, inclusief stip                                                                                                                                                               | de muziekrenderer tekent de noot die de IR geeft                                 | 2    |
| Leesbaarheid L3                                    | Koppelteken tussen lettergrepen is geen melisma                                                                                                                                                                         | ja, waar Score-IR `begin`/`middle`/`end` zet                               | 2    |
| Checklist S10, leesbaarheid M1                     | Maatnummer bij de eerste maat van elk systeem                                                                                                                                                                           | nee                                                                        | 2    |
| Leesbaarheid M3, schermeis O4                      | Geen maatsoort op het blad                                                                                                                                                                                              | ja (niet gezet)                                                            | 2    |

De VSA-strepen uit de spike zijn een beeld, geen vervanging van
checklist S13. In het beeld «noten met VSA» tekent de muzieklaag de
extender en de slur, en de VSA-laag de hoogte van de sopraan plus de
lengte-onderstreping. In het beeld «noten zonder strepen» ontbreekt
die VSA-laag. In het beeld «kale VSA» ontbreken de balken. Zie §4.2.

### 3.4 Cues, systeem, accolade

| Id                                  | Keuze                                                                                          | Spike                                              | Fase |
| ----------------------------------- | ---------------------------------------------------------------------------------------------- | -------------------------------------------------- | ---- |
| Checklist S15, S19, leesbaarheid C1 | `@tekst` boven de gecue-de maat; meer regels als de bron een regeleinde heeft; spaties blijven | litanie: ja, nog grof                              | 2    |
| Leesbaarheid C6                     | Cue mag de maat iets verbreden; een holle maat met de noten links is slechter                  | deels (maat wordt breder dan de tekst)             | 2    |
| Checklist S14, S18, leesbaarheid C5 | Accolade alleen aan het begin van een systeem                                                  | ja zolang er één systeem is                        | 2    |
| `@nieuw-systeem`                    | Nieuwe regel. `@tekst` dwingt zelf geen nieuwe regel af (leesbaarheid C2)                      | ja (`newSystem` + O8 `--system-width`)             | 2    |
| Schermeis O7                        | Tekst aan een systeemovergang niet afkappen                                                    | deels (afbreken tussen maten; geen mid-lyric-knip) | 2    |
| Schermeis O8–O9                     | Cue blijft bij de maat; lange cue mag naar één regel als die past                              | nee                                                | 2    |
| Schermeis O10                       | Noten en lettergrepen in de maat centreren waar dat de leesbaarheid dient                      | nee (tijd-raster)                                  | 5    |

### 3.5 Wat níet op de kale tekening staat

Kale muziek is alleen de notenbalk. Titel, componist, copyright en
colofon komen uit de samenstelling van de pagina
([kale muziek](kale-muziek-svg-en-uitgaven.md)).

| Id                                       | Keuze                                                             | Spike           | Fase            |
| ---------------------------------------- | ----------------------------------------------------------------- | --------------- | --------------- |
| Schermeis O1                             | Geen titel, componist of copyright in het SVG                     | ja              | 2               |
| Schermeis O2                             | Geen partijnamen                                                  | ja              | 2               |
| Schermeis O3, leesbaarheid acceptatie 12 | Geen metronoom-teken. `@tempo` blijft beschikbaar om af te spelen | ja (niet gezet) | 2               |
| Checklist P4, leesbaarheid P6            | Copyright-regel en colofon: later, en niet in de kale SVG         | n.v.t.          | buiten dit plan |

### 3.6 Navigatie op het blad

| Id              | Keuze                                                                                                           | Spike | Fase |
| --------------- | --------------------------------------------------------------------------------------------------------------- | ----- | ---- |
| Checklist S20   | Volta-haken alleen boven de sopraan-alt-balk. Herhaalstrepen op beide balken. Segno en Coda niet in de accolade | nee   | 2    |
| Speelplan       | Zelfde tekens als partituur-MusicXML (Segno, Fine, D.S., Coda)                                                  | nee   | 2    |

Een stuk met volta of Segno hoort in de proefset vóórdat checklist S20
«gedaan» wordt. De drie spike-stukken hebben dat niet.
`examples/bug-cases/trisagion-8a-hemelum.mvsa` dekt herhaling plus
`@nieuw-systeem`. Een speelplan-stuk komt uit
[speelplan](../specification-mvsa/speelplan.md).

### 3.7 Scherm, afdruk, oefenen

| Keuze                                                                       | Waar de keuze nu staat                                    | Eigen tekening                                                                                          |
| --------------------------------------------------------------------------- | --------------------------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| Scherm is geen MuseScore-pagina                                             | [kale muziek §4](kale-muziek-svg-en-uitgaven.md)          | De tekening is één of meer systemen, geen A4-pagina                                                     |
| Afdruk bouwt op een hoge kale SVG, gesneden naar A4                         | dezelfde afspraak                                         | Blijft MuseScore tot fase 6 een eigen besluit is                                                        |
| Oefenen (CoriB) gebruikt hetzelfde beeld; solo en cursor zijn een laag erop | [CoriB](corib-mvp.md), [partituur-ir §7](partituur-ir.md) | De noten krijgen stabiele kenmerken (`data-voice`, maat, index). De speler zelf is een ander werkplan   |
| Telefoon en tablet zonder handmatig zoomen                                  | [gebruikseisen §2](gebruikseisen-dragers.md)              | Meeschalen is het spike-bewijs. Opnieuw afbreken bij een smal venster is fase 5                         |
| Vier losse partijen voor Coria                                              | checklist M-reeks                                         | Blijft het afspeelbestand voor Coria. De eigen tekening is de partituur (twee balken), niet dat bestand |

---

## 4. Keuzes

### 4.1 Lettertype en muziektekens

| #   | Stand        | Keuze                                                                                                                                                                                                                                                                                                       |
| --- | ------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| K1  | gekozen      | Zangtekst en cues in Source Sans 3, gewicht 400. **Verhouding** uit L2/S7 is leidend (letterhoogte ≈ 2,6 × spatium; bij MuseScore-Style 13/12 pt). Eigen muziekrenderer: balkstap `SP=12`, letters volgen die ratio (≈ 23/22 pt) — niet star CSS 13 pt naast een grotere nootkop. Een zwaarder gewicht kan later. |
| K2  | gekozen      | Alle muziektekens als Leland-contouren in het SVG (OFL, `assets/fonts/leland/`). Maatnummers Edwin Italic; tekst Source Sans 3. Geen afhankelijkheid van fonts op de pc.                                                                                                                                    |
| K4  | besloten     | OSMD is vervallen (fase 4, 2026-12-06). MuseScore blijft voor afdruk en bewerken; de site gaat over op de muziekrenderer (fase 5).                                                                                                                                                                                                                    |

### 4.2 Drie beelden, plus schrift

K3 als «VSA aan of uit» is de verkeerde vraag. Een stuk, bijvoorbeeld
een tropaar, moet in drie beelden kunnen. De pagina die op het scherm
staat (de Markdown van die pagina) noemt het startbeeld. De UI laat de
lezer wisselen. De muziekrenderer levert de beelden; de muziekrenderer kiest niet
welk beeld de pagina opent.

| Beeld                  | Wat de lezer ziet                                                                 | Waar dat vandaag al bestaat                                      |
| ---------------------- | --------------------------------------------------------------------------------- | ---------------------------------------------------------------- |
| Kale VSA               | Lettergrepen met hoogte- en lengtestrepen. Geen notenbalk.                        | [`vsa svg`](../formats/vsa-svg.md) voor eenstemmige `.vsa`       |
| VSA met noten          | Dezelfde strepen, plus de partituur (twee balken, recite, melisma).               | De spike                                                         |
| Noten zonder strepen   | De partituur zonder die VSA-strepen.                                              | De eigen muziekrenderer (`--view notes`) en de MuseScore-SVG           |

Regels voor de strepen, in de twee beelden die ze tonen:

- Hoogte van de **melodiestem** (`meta.melodie` uit Score-IR, default `S`),
  niet vier rijen.
- Een kale `-` blijft weg. Die streep komt alleen in een melisma dat ook
  stijgt of daalt (`-&/` of `-&\`).
- Een onderstreping staat op de nootpositie waar de bron een lengteteken
  heeft (`_`, `__`). Bij «lu_&~&~&_» zijn dat de eerste en de laatste noot.
- De strepen zijn dikker en langer dan de kale-VSA-default van de spike;
  gestapelde lengtestrepen (`__`) hebben meer onderlinge ruimte dan EHMs.
- Hoogtestrepen (EHM) in **oker** (`#b86e00`); lengtestrepen (ELM) blijven
  rood — zo blijven ze leesbaar naast zwarte noten en stokken.
- **O14 (verbeterronde stap 9):** EHM en ELM krijgen elk een **vrije
  strook** (geen overlap met stokken, koppen, punten of bogen van welke
  stem ook; tekstzone zo nodig hoger). Gestapelde EHM’s (2 t/m 5 strepen,
  `/2`…`/5` en `\\2`…`\\5`) zijn in één oogopslag te tellen: wit tussen
  twee strepen **minstens 2×** de streepdikte. De hoogte van de EHM-strook
  én van de ELM-strook volgt de **hoogste stapel in het hele stuk** en is
  in **elk systeem gelijk** (geen verspringende balk-/tekstafstand).
  Niets mag `/5` of `\\5` raken. Sprongen groter dan 5: één streep + cijfer.
- Breedte van EHM/ELM = lengte op de **x-as** (niet de lijndikte). De eigen
  muziekrenderer zet `glyph_width_cap` op `vsa_width`, anders blijft de kale-VSA-
  lettercap (~`unit×1,35`) A en D even kort. **Nu:** EHM en ELM delen
  default **`vsa_width` = 1,5× zwarte nootkop** (`DEFAULT_VSA_WIDTH`,
  **O15**) voor **EHM**. **O13:** alleen **ELM** variabel — `_` en `__`
  zijn volle strepen met dezelfde breedte (lettergreep, klem 1,25×–2,4×;
  melisma 1,5×, bij krapte tot 1,25×); half alleen uit `.` (`_.` /
  `-.` / `~.`); wit tussen naburige strepen (`SIGN_GAP`). Gestapelde
  `__` houdt vaste stack-gap. De kale `.vsa`-SVG blijft ongewijzigd.
- Bij «VSA met noten» blijven melismabogen van alt en tenor weg (alleen
  sopraan en bas), zodat de strepen leesbaar blijven.
- Same-pitch hold (S13/M5a): in Score-IR als `tieStart`/`tieStop`; de
  muziekrenderer tekent een tie, geen melisma-slur. Slur alleen bij toonwissel.
- De strepen vervangen de extender van checklist S13 niet. Die extender
  hoort bij «noten zonder strepen» en bij «VSA met noten».

Transliteratie is een tweede as, geen vierde beeld. Dezelfde drie
beelden moeten kunnen met de brontekst en met de getranslitereerde
tekst. Het schrift volgt het besluit in
[kerkslavisch-transliteratie §5a](kerkslavisch-transliteratie.md#5a-besluiten-productmodel-nu):
zelfde lettergrepen, ander schrift, geen nieuwe melodie, en vandaag een
bestand mét en een bestand zonder de tweede tekstregel. «Alleen de
transliteratie, zonder de bronregel» staat daar als later. De drie
beelden gelden voor elk van die schriftvormen. Nederlands en
kerkslavisch met een andere lettergreepdeling blijven aparte
uitvoeringsvormen, geen weergave van elkaar.

De pagina en de UI horen bij de bibliotheek, niet bij een nieuwe
checklist hier.

| Wie                    | Wat                                                                                                       |
| ---------------------- | --------------------------------------------------------------------------------------------------------- |
| Tooling                | Maakt de afgeleiden: drie beelden, en per beeld de schriftvariant die §5a al kent.                        |
| Markdown van de pagina | Noemt het startbeeld (een tropaar opent bijvoorbeeld als kale VSA, een litanie als noten zonder strepen). |
| UI                     | Wisselt beeld en schrift. Download en print volgen het gekozen bestand.                                   |

Aanbeveling voor de bestanden: aparte SVG’s, dezelfde werkwijze als de
bestaande schakelaar met/zonder transliteratie. Eén SVG met verborgen
lagen kan later, als de wissel zonder nieuw bestand moet. De pagina
ziet hoe dan ook drie beelden van dezelfde bron, niet drie zangstukken.

### 4.3 Horizontale layout (eigen muziekrenderer)

**Canonieke hub** voor O1–O36:
[formats/eigen-partituur-svg.md](../formats/eigen-partituur-svg.md)
(§Opmaakchecklist). Samenvatting ook op
[mvsa-svg](../formats/mvsa-svg.md) §Leesbaarheid.

Dit plan houdt alleen nog context (drie beelden, proces, dekkingstabel).
Nieuwe of gewijzigde O\*-regels horen in die formatpagina, niet hier.

### 4.4 Verbeterronde — vaste procesregel

Geldt voor **elke** stap van deze verbeterronde, ook voor al uitgevoerde
stappen (naleving achteraf waar nog een gat staat). Zie
[contract-index §Nieuwe regel](../formats/contract-index.md#nieuwe-regel--contracten--naleving).

1. **Hub eerst** — elke afgesproken opmaakregel krijgt een **eigen
   regel-id** (**O\***, opmaak) in
   [formats/eigen-partituur-svg.md](../formats/eigen-partituur-svg.md).
   Geen regel alleen in chat of alleen in code. Letter **E\*** is
   voorbehouden aan [mvsa-vsa-contract](../formats/mvsa-vsa-contract.md).
2. **Formatpagina’s + index** — samenvatting + id + link op
   [mvsa-svg](../formats/mvsa-svg.md) §Leesbaarheid en de hub-rij in de
   [contract-index](../formats/contract-index.md); bij wijziging alle
   toepasselijke formatcontracten.
3. **Test met regel-id** — minstens één test die faalt als de regel
   breekt; docstring/naam noemt het id (bijv. `test_o12_…`, `"""O12: …"""`).
4. **Eigen contractpagina** — **gedaan**: O\* wonen in
   [formats/eigen-partituur-svg.md](../formats/eigen-partituur-svg.md);
   dit plan verwijst alleen nog; de contract-index hub-rij wijst daarheen.
5. **Afronding** — dekkingstabel bijhouden (afspraak → id → docs → test);
   markeer wat nog ontbreekt.

#### Dekkingstabel (stand nu)

| Afspraak (verbeterronde)                         | Regel-id   | Plaats in documenten                                                                                         | Testnaam                                                                                                                                         | Status                                      |
| ------------------------------------------------ | ---------- | ------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------- |
| Unisono offset / gedeelde kop                    | O11        | formats/eigen-partituur-svg; mvsa-svg; contract-index                                                        | `test_o11_hemelum_m3_m12_unison_offset_measured` (+ M6-unit)                                                                                     | ok                                          |
| Default EHM 1,5× nootkop                         | O15        | formats/eigen-partituur-svg; mvsa-svg                                                                        | `test_o15_default_vsa_width_is_one_and_half_noteheads`; `test_o15_default_vsa_width_measured_on_ehm_and_elm`                                     | ok                                          |
| Kolomminima / surplus / SIGN_GAP                 | O12        | formats/eigen-partituur-svg; mvsa-svg; contract-index                                                        | `test_o12_hemelum_column_gaps_notes_and_vsa_notes`                                                                                               | ok                                          |
| Wit maatstreep↔inkt ≈ ½ nootafstand, L=R         | O3 + O6    | formats/eigen-partituur-svg; mvsa-svg                                                                        | `test_o6_hemelum_bar_side_half_note_gap_from_ink`; `test_o6_notes_evenly_spaced_with_o3_bar_pad`                                                 | ok                                          |
| Regelverdeling / systeembalans (stap 5)          | O16        | formats/eigen-partituur-svg; mvsa-svg; contract-index                                                        | `test_o16_pack_avoids_lonely_when_pairing_possible`                                                                                              | ok                                          |
| Voortekening→eerste noot vast (stap 6)           | O17        | formats/eigen-partituur-svg; mvsa-svg; contract-index                                                        | `test_o17_key_sig_to_first_note_gap_does_not_stretch`                                                                                            | ok                                          |
| Slurs stokzijde (stap 7)                         | O18        | formats/eigen-partituur-svg; mvsa-svg; contract-index                                                        | `test_o18_slur_just_inside_stem_end_or_beyond_head`                                                                                           | ok                                          |
| Lyrics: koppelteken vs verlengstreep (stap 8)    | O19        | formats/eigen-partituur-svg; mvsa-svg; L3/K4                                                                 | `test_o19_extender_only_after_word_final_syllable`                                                                                               | ok                                          |
| Vrije VSA-strook + gestapelde EHM (stap 9)       | O14        | formats/eigen-partituur-svg; mvsa-svg; contract-index                                                        | `test_o14_ehm_stack_gap_at_least_two_stroke_widths`; `test_o14_strip_height_equal_across_systems`; `test_o14_low_alto_stem_clears_max_ehm_stack` | ok                                          |
| Variabele ELM-breedte (stap 10)                  | O13        | formats/eigen-partituur-svg; mvsa-svg; contract-index                                                        | `test_o13_full_underscore_same_width_half_only_from_dot`                                                                                         | ok                                          |
| Verticale ruimte op inkt (0,75 SP / 1,5 SP)      | O20        | formats/eigen-partituur-svg; mvsa-svg; contract-index                                                        | `test_o20_vertical_gaps_balanced_on_ink`                                                                                                         | ok                                          |
| Eerste noot dicht na de voortekening             | O17        | formats/eigen-partituur-svg; mvsa-svg                                                                        | `test_o17_first_notehead_close_after_key_signature`                                                                                              | ok                                          |
| Lijndiktes en bogen                              | O23        | formats/eigen-partituur-svg; mvsa-svg                                                                        | `test_o23_line_weights_and_bows`                                                                                                                 | ok                                          |
| Balkhoogte als MuseScore                         | O24        | formats/eigen-partituur-svg; mvsa-svg                                                                        | `test_o24_staff_height_relative_to_staff_length`                                                                                                 | ok                                          |
| Boogvorm en ties                                 | O25        | formats/eigen-partituur-svg; mvsa-svg                                                                        | `test_o25_slur_lies_outside_tie_on_shared_note`                                                                                                  | ok                                          |
| Eigen format-contractpagina (ná laatste stap)    | O1–O19     | [formats/eigen-partituur-svg.md](../formats/eigen-partituur-svg.md)                                          | n.v.t.                                                                                                                                           | ok                                          |

---

## 5. Contracten

Geen tweede checklist. De hubs blijven de norm.

Wel een nieuw **kanaal** in de contract-index, pas als fase 3 een
aanroep heeft: «eigen SVG» naast MuseScore. Dat kanaal linkt
naar dezelfde checklistregels. Alleen waar de verf anders móet dan de
hub nu beschrijft, komt er één zin bij de bestaande regel, in dezelfde
wijziging als de code. Voorbeelden die zo'n zin kunnen worden, en niet
eerder:

| Onderwerp                | Waarom een zin, geen nieuwe checklist                                                                                                                                                                  |
| ------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Spacer van checklist S8  | De muziekrenderer zet geen nootkop; zie [eigen-partituur-svg](../formats/eigen-partituur-svg.md) §Recite. (De OSMD-adapter voor `notehead none` is vervallen.) |
| Extender en VSA          | Twee lagen in het beeld «VSA met noten». De extender hoort bij checklist S13. De strepen horen bij het beeld uit §4.2, niet bij een aparte checklist.                                                  |
| Maatstreep               | Lijn plus, bij herhaling, twee Leland-`repeatDot`. Geen aparte glyph-norm                                                                                                                              |
| Systeemhaak              | Rechte Leland-bracket (verticale balk + `bracketTop`/`bracketBottom`) + beginmaatstreep 0,18 sp; alleen aan systeembegin (S18). Maatnummer (S10) Edwin Italic, links op x=0, baseline yTop-1,90 sp     |
| Soft hyphen-plaatsing    | L3/K4 = welk streepje; **O1** = waar het staat; **O19** = verlengstreep alleen woord-eind — hub [eigen-partituur-svg](../formats/eigen-partituur-svg.md)                                               |
| Maatvulling / systemen   | **O2–O4**, **O8**, **O16** — hub [eigen-partituur-svg](../formats/eigen-partituur-svg.md)                                                                                                              |
| Voortekening             | **O5**, **O9**, **O17** — hub [eigen-partituur-svg](../formats/eigen-partituur-svg.md)                                                                                                                 |
| Zijpad vs nootafstand    | **O6** — hub [eigen-partituur-svg](../formats/eigen-partituur-svg.md)                                                                                                                                  |
| Cue-hoogte               | **O7** — hub [eigen-partituur-svg](../formats/eigen-partituur-svg.md)                                                                                                                                  |
| Lettergreep-afstand      | mscz-leesbaarheid reviewpunt 2 / P3a; eigen: **O10** — hub [eigen-partituur-svg](../formats/eigen-partituur-svg.md)                                                                                    |
| Kolomminima / surplus    | **O12** — hub [eigen-partituur-svg](../formats/eigen-partituur-svg.md)                                                                                                                                 |
| Variabele ELM-breedte    | **O13** — hub [eigen-partituur-svg](../formats/eigen-partituur-svg.md)                                                                                                                                 |
| VSA-strook / EHM-stapels | **O14** — hub [eigen-partituur-svg](../formats/eigen-partituur-svg.md)                                                                                                                                 |
| Default EHM-breedte      | **O15** — hub [eigen-partituur-svg](../formats/eigen-partituur-svg.md)                                                                                                                                 |
| Systeembalans            | **O16** — hub [eigen-partituur-svg](../formats/eigen-partituur-svg.md)                                                                                                                                 |
| Voortekening→1e noot     | **O17** — hub [eigen-partituur-svg](../formats/eigen-partituur-svg.md)                                                                                                                                 |
| Slurs stokzijde          | **O18** — hub [eigen-partituur-svg](../formats/eigen-partituur-svg.md)                                                                                                                                 |
| Koppel vs verleng        | **O19** — hub [eigen-partituur-svg](../formats/eigen-partituur-svg.md)                                                                                                                                 |

Fase 4 is besloten. Nog niet doen in de contract-hubs:

- Een nieuw standaardproduct in de productcatalogus.
- De M-reeks (Coria) wijzigen. Die reeks blijft het afspeelbestand.

Wel doen zodra een fase code tekent die een regel raakt: de test noemt
het id, en de hub krijgt de zin als de emit afwijkt. Dat is dezelfde
regel als bij elke export-wijziging
(`.cursor/rules/contracten-eerst.mdc`).

---

## 6. Invoer en uitvoer

### Invoer

| Invoer                                    | Rol                                                                                        |
| ----------------------------------------- | ------------------------------------------------------------------------------------------ |
| Score-IR, profiel `partituur`, versie 0.1 | De enige invoer van de muziekrenderer                                                            |
| `.mvsa`, `.vsa`, `.mscz`                  | Bron voor `{straat} score-ir`. De muziekrenderer roept die export aan of krijgt het JSON-bestand |
| MusicXML, inclusief `*.from-ir.musicxml`  | Blijft de bron van de Inzet-knop. De muziekrenderer gebruikt dat bestand niet                    |
| MuseScore-SVG                             | Blijft fallback en afdrukbouwsteen                                                         |

De muziekrenderer weigert een onbekende `format` of een onbekende major van
`version`, dezelfde poort als in [partituur-ir §7](partituur-ir.md).

### Uitvoer per fase

| Fase          | Bestand                                                                                              | Wie het gebruikt                |
| ------------- | ---------------------------------------------------------------------------------------------------- | ------------------------------- |
| 0–2           | SVG in de spike-map, niet een standaardproduct                                                       | Review van de platen            |
| 3             | `lied.mvsa.eigen-notes.svg` (en `eigen-vsa-notes`, `eigen-vsa`); geen vervanging van `lied.mvsa.svg` | Vergelijken op dezelfde stukken |
| 4, na besluit | Dan pas een naam in de productcatalogus, en een zin in kale muziek §4                                | Site                            |
| 5             | Hetzelfde SVG, met systeemafbreuk voor een smal venster                                              | Tablet en telefoon              |
| 6             | Alleen na een apart besluit: hoge SVG die de paginasnijder kan snijden                               | `index.md.pdf`                  |

Fase 2 levert per stuk de drie beelden uit §4.2, als aparte SVG's.
Elk bestand heeft een viewBox en de eigen breedte. Een venster dat
smaller is verkleint de plaat; de regelindeling ligt vast bij het
tekenen (`--system-width`).
Achtergrond wit, met een latere vlag voor transparant, gelijk aan
[`mvsa svg`](../formats/mvsa-svg.md).

Geen titelblok in het bestand. De pagina-Markdown zet de titel.

Stabiele kenmerken op noten en lettergrepen (`data-voice`, maat, index,
soort noot) blijven in het SVG. CoriB kan daar later een cursor of een
solo op zetten zonder een tweede tekening.

---

## 7. Fasering

Geen kalender. Elke fase is klaar als de «klaar wanneer»-zin waar is.
Een volgende fase begint niet omdat de vorige «bijna» is.

### Fase 0 — dit werkplan

Klaar wanneer het plan in [Plannen](README.md) staat en de
productiezin in kale muziek §4 ongewijzigd is.
Geen renderer, geen CLI, geen contract-hub.

### Fase 1 — lettertype en beelden

K1 is gekozen: Source Sans 3, gewicht 400; optische L2-verhouding
(letterhoogte ≈ 2,6 × spatium), niet star 13 pt naast een willekeurige balkstap.
Het weergavemodel is gekozen: drie beelden, schrift als aparte as,
startbeeld in de pagina-Markdown, wissel in de UI (§4.2).
K2 is gekozen: Leland voor alle muziektekens in de eigen SVG.
K4 blijft het uitgangspunt. Deze fase is daarmee klaar. Fase 2 hoeft
niet op een extra ja te wachten.

### Fase 2 — de muziekrenderer dekt de tabel

De spike-muziekrenderer groeit tot de rijen in §3 met fase 2 een test hebben.
De test controleert het contract (stokrichting, géén nootkop op een
spacer, slur alleen over de toonwissel, extender aanwezig, Source Sans 3,
herhaalpuntjes, cue boven de maat, geen titel).
De test controleert geen pixels.

Proefset, in deze volgorde:

1. Alleluia toon 8 en toon 2 (recite, melisma, de twee notenbeelden).
2. Vredeslitanie (1a) (maatstrepen, herhaling, cues), als noten zonder strepen.
3. `examples/bug-cases/trisagion-8a-hemelum.mvsa` (`@nieuw-systeem` en herhaling), ook als kale VSA.
4. Eén speelplan-stuk met Segno of volta, vóór checklist S20.

Klaar wanneer die bronnen de fase-2-rijen halen en elk stuk de drie
beelden uit §4.2 kan leveren vanuit dezelfde Score-IR. Kale VSA voor
een eenstemmige `.vsa` blijft de bestaande `vsa svg`; de nieuwe eis is
dat een `.mvsa`-tropaar hetzelfde soort beeld krijgt, zonder notenbalk.

Die zin is waar voor de proefset in `tests/test_eigen_svg.py`.
De volta-haak loopt over de maten van het slot, alleen boven de
sopraan-alt-balk. Achtsten en korter in dezelfde tel krijgen een balk;
een losse achtste krijgt een vlag. Melisma-slur en tie zijn gevulde
bogen (spits, midden ~0,2 sp); de slur ankert voorbij de stok, de tie
dicht bij de kop (S13/L4/S2).

Buiten fase 2: site, `products`, A4, cursor.

### Fase 3 — naast OSMD kunnen draaien (gedaan)

De aanroep is `mvsa svg --engine eigen`.
De default blijft MuseScore. `--view` is `notes` (default),
`vsa-notes` of `vsa`. Zonder `-o` heet het bestand
`lied.mvsa.eigen-notes.svg` (of `eigen-vsa-notes` / `eigen-vsa`).
Met `--translit` komt daar het bestaande translit-stuk bij, bijvoorbeeld
`lied.mvsa.eigen-notes.translit-nls.svg`.
`--lyrics-font-size` en `--cue-font-size` gelden.
`--system-width` zet de regelbreedte (default 1200). `none` breekt
alleen op `@nieuw-systeem`. Het SVG heeft de eigen breedte; een pagina
mag het verkleinen met `max-width: 100%`. Het rekt niet meer uit tot
de volle vensterbreedte.
Een ander `--lyrics-font` of `--cue-font` dan Source Sans 3 weigert
de aanroep. MuseScore-Style (afstand, marges, compact) weigert ook.
De aanroep schrijft geen products-meta en overschrijft `lied.mvsa.svg` niet.

Klaar wanneer dezelfde drie spike-stukken én de trisagion via die
aanroep een SVG geven, de test in CI draait, en de bibliotheek nog
steeds OSMD toont. Die aanroep en die test zijn er.

### Fase 4 — besluit

**Besloten op 2026-12-06: doorgaan.** De beheerder keurde de proefplaten
goed. De muziekrenderer vervangt OSMD: `--engine osmd`, `scripts/osmd-svg` en het
S8-plan van OSMD zijn verwijderd, de S8-eis staat in
[eigen-partituur-svg](../formats/eigen-partituur-svg.md) §Recite en
[kale muziek §4](kale-muziek-svg-en-uitgaven.md) is omgezet.

### Fase 5 — smal venster en de site

Alleen na een «doorgaan» in fase 4.

- Systeemafbreuk zodat een telefoon niet één miniatuur van een hele
  regel toont ([gebruikseisen §2](gebruikseisen-dragers.md)).
- Inbedden in de bibliotheek-shortcode `muziek`, op dezelfde Score-IR.
- CoriB blijft één beeld: mute, solo en cursor gebruiken de kenmerken
  uit §6. De speler zelf volgt [corib-mvp](corib-mvp.md), niet dit plan.

Klaar wanneer een bekend stuk op een smalle breedte leesbaar blijft
(lettergrepen niet door elkaar, cue bij de maat) en de shortcode de
eigen SVG kan tonen zonder de MuseScore-fallback te verwijderen.

### Fase 6 — afdruk

Apart besluit. De hoge MuseScore-SVG voedt `index.md.pdf` nu.
Een eigen hoge SVG mag die rol pas overnemen als de systeemsnee naar A4
dezelfde stukken kan snijden. Checklist P6 (A4 staand) en de marges uit
checklist S7 horen bij die fase, niet bij het scherm.

---

## 8. Gebruik

### De platen bekijken

Voorbeelden staan in `examples/spikes/eigen-svg/` (`index.html`).
Opnieuw maken, op een Windows-pc met deze repo:

```cmd
cd /d C:\Git\orthodox-ronl\VSA-tooling
mvsa svg examples\bug-cases\corib\alleluia-toon-8.mvsa --engine eigen --view vsa-notes -o examples\spikes\eigen-svg\alleluia-toon-8.vsa-notes.svg
mvsa svg examples\bug-cases\corib\alleluia-toon-8.mvsa --engine eigen --view notes -o examples\spikes\eigen-svg\alleluia-toon-8.notes.svg
mvsa svg examples\bug-cases\corib\alleluia-toon-8.mvsa --engine eigen --view vsa -o examples\spikes\eigen-svg\alleluia-toon-8.vsa.svg
```

De default-sibling zonder `-o` is `alleluia-toon-8.mvsa.eigen-vsa-notes.svg`
naast de bron, niet het product `alleluia-toon-8.mvsa.svg`.
De regelindeling volgt `@nieuw-systeem` en `--system-width`.
Een smaller venster verkleint de plaat; een andere regelbreedte
maak je met `--system-width`.

### Naast MuseScore

De beheerder draait de gewone straat, met `--engine eigen`, en legt
het bestand naast de MuseScore-SVG.
De site verandert niet vanzelf.

### Voor een koorlid

Op de site volgt het beeld de muziekrenderer in fase 5. Een telefoon krijgt pas
een eigen indeling in fase 5. Tot die tijd is meeschalen een zoom, geen
nieuwe regelafbreuk. Dat verschil hoort in de besluitfase genoemd te
worden, omdat [gebruikseisen §2](gebruikseisen-dragers.md) «zonder
handmatig zoomen» vraagt en zoom alleen dat niet waarmaakt.

### Voor oefenen

CoriB tekent niet zelf. Als de eigen SVG het scherm wordt, leest CoriB
dezelfde Score-IR en hetzelfde SVG. Solo en cursor zijn lagen op de
noten, geen tweede partituur.

---

## 9. Scripts, tests, beheer

### Code

| Onderdeel        | Nu                                                                        | Later                                              |
| ---------        | --                                                                        | -----                                              |
| Muziekrenderer         | `src/vsa/eigen_svg.py` (`render_score_ir_svg`, `mvsa svg --engine eigen`) | Blijft één codepad voor de drie beelden            |
| Leland-contouren | `src/vsa/bravura_glyphs.py` + `assets/fonts/leland/` (OFL)                | Contouren in SVG; OTF alleen als extractiebron     |
| Source Sans 3    | `assets/fonts/source-sans-3/*.woff2`                                      | Geen tweede kopie van het lettertype               |
| MuseScore Style  | `vsa.mscz_partituur`                                                      | Blijft het afdruk- en bewerkpad                    |

De muziekrenderer houdt één codepad. Scherm, latere afdruk en CoriB delen
die muziekrenderer. Een aparte «mooie» en «snelle» variant is precies de
splijt die OSMD en MuseScore kostten.

### Tests

Eén pytest-bestand per fase-2-rij is te veel. Eén bestand dat de
proefset laadt en per contract-id een bewering doet, is genoeg.
Naam van het id in de test (`S8`, `S13`, `L2`), niet alleen een vrije zin.

Geen pixelvergelijking met MuseScore. De acceptatie is de tabel in §3
plus het oog van een beheerder op de platen in fase 4.

CI draait `tests/test_eigen_svg.py` in de bestaande Python-run (`vsa-ci`).
Geen extra workflow: de aanroep is Python, zonder Node en zonder MuseScore.

### Wat een beheerder bijhoudt

| Wijziging                                              | Waar                                                                                     |
| ------------------------------------------------------ | ---------------------------------------------------------------------------------------- |
| Een partituur-afspraak (stok, recite, melisma, streep) | De hub in de contract-index. Daarna de muziekrenderer én MuseScore                         |
| Alleen de verf (dikte van een lijn, vorm van een boog) | De muziekrenderer en de spike-plaat. Geen hub                                                  |
| Lettertype of puntgrootte                              | Checklist S7 en leesbaarheid L2, niet een lokale constante                               |
| Welk beeld de site toont                               | Kale muziek §4 (besloten: de muziekrenderer)                                                   |
| Colofon, titel, koormapnummer                          | Bibliotheek-samenstelling, niet de muziekrenderer                                              |

Bron (de org-repo met de normatieve termen) krijgt geen kopie van dit
plan. Een zin met een link is genoeg als iemand daar het schermpad
beschrijft.

### Kosten die dit plan bewust nog niet maakt

- MuseScore uit de afdruk halen.
- De catalogus opnieuw genereren.
- Een tweede Score-IR voor «oefenen».
- Optische spatiering per nootkop. De muziekrenderer houdt al een klein gat
  tussen lettergrepen en plakt maten aan elkaar; fijnere ontwijking niet.

---

## 10. Documentatie

| Moment      | Bijwerken                                                                                                                                                                                         |
| ----------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Nu (fase 0) | Dit bestand, [Plannen](README.md), de navigatie, een verwijzing vanuit [kale muziek §4](kale-muziek-svg-en-uitgaven.md) en [partituur-ir §8](partituur-ir.md)                                     |
| Fase 2      | De muziekrenderer en `tests/test_eigen_svg.py`. Voorbeelden in `examples/spikes/eigen-svg/`                                                                                                             |
| Fase 3      | Man-pagina van `mvsa svg`, [mvsa-svg](../formats/mvsa-svg.md), één rij in de contract-index («eigen SVG», link naar de bestaande id's). Die drie zijn bijgewerkt                                  |
| Fase 4      | Kale muziek §4, alleen als het besluit «doorgaan» is. Anders een zin «bekeken en niet overgenomen» in dit plan                                                                                    |
| Fase 5      | Bibliotheek `schermpartituur.md` (link, geen tweede checklist) en [CoriB](corib-mvp.md) als de speler het SVG gaat lezen                                                                          |

Handleidingen voor een koorlid (hoe de site eruitziet) horen bij de
bibliotheek, niet bij dit plan.

---

## 11. Grens van de mooiheid

Met Source Sans 3, Bravura-contouren, echte streepdiktes en de
contracten uit §3 kan het beeld voor dit SATB-repertoire als partituur
gelden. Dat is het doel van fase 2 en het materiaal voor het besluit
in fase 4.

Daarboven wordt het duur, en dat hoort niet in deze ronde:

- noten die elkaar per kop ontwijken, voorbij het kleine gat tussen lettergrepen;
- een boog die per tussenstok een knik maakt (de muziekrenderer zet één boog
  van eerste naar laatste en tilt die tot de stokpunten vrij blijven);
- een balk die de helling per noot optisch bijstelt
  (achtsten en korter delen al één balk);
- een venster dat de regel opnieuw afbreekt zonder het bestand opnieuw
  te tekenen (`--system-width` kiest de breedte bij het maken);
- gelijkheid op de pixel met een MuseScore-export.

Als fase 2 die eerste lijst nodig blijkt te hebben om überhaupt
leesbaar te zijn, zou het werkplan stoppen (niet gebeurd: fase 4 is «doorgaan»).
De spike is dan het bewijs dat het model klopt en de verf duurder is
dan een ander programma bijsturen.

---

## 12. Open punten

| Punt                                                             | Waar het landt                                                                                                                                                                                                                                                |
| ---------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| K1 zwaarder dan MuseScore (gewicht 600)                          | Later, als de platen in Source Sans 3 400 dat vragen. Niet in fase 2                                                                                                                                                                                          |
| Alleen transliteratie, zonder de bronregel                       | Al «bewust later» in [kerkslavisch-transliteratie §5a](kerkslavisch-transliteratie.md#5a-besluiten-productmodel-nu). De drie beelden wachten daar niet op                                                                                                     |
| Welk startbeeld een pagina krijgt                                | De Markdown van die pagina (bibliotheek), niet de muziekrenderer                                                                                                                                                                                                    |
| «ont-ferm» zonder koppelteken                                    | Opgelost: de export houdt `syllabic` begin/end van het woordstreepje, ook als de lettergreep één noot is (leesbaarheid L3, checklist K4). De muziekrenderer zet dan het streepje                                                                                    |
| Meerdere cues in één maat, of een cue midden in de maat          | Al open in [partituur-ir §9](partituur-ir.md). De muziekrenderer volgt het anker dat de IR geeft                                                                                                                                                                    |
| Afspelen van een spacer (klinkt niet) tegenover de layout        | Blijft de vraag uit CoriB. De tekening volgt `print.spacer`                                                                                                                                                                                                   |
| Of fase 6 ooit de MuseScore-SVG als afdrukbouwsteen vervangt     | Apart besluit, niet stil meenemen met fase 4                                                                                                                                                                                                                  |
| Verbeterronde stap 6 — voortekening→eerste noot vast (O17)       | **Gedaan** (O17; `test_o17_…`; hub formats/eigen-partituur-svg).                                                                                                                                                                                              |
| Verbeterronde stap 7 — slurs stokzijde (O18)                     | **Gedaan** (O18; `test_o18_…`; hub formats/eigen-partituur-svg).                                                                                                                                                                                              |
| Verbeterronde stap 8 — koppelteken vs verlengstreep (O19)        | **Gedaan** (O19; `test_o19_…`; hub formats/eigen-partituur-svg).                                                                                                                                                                                              |
| Verbeterronde stap 9 — VSA-strook + gestapelde EHM (O14)         | **Gedaan** (O14; `test_o14_…`; hub formats/eigen-partituur-svg).                                                                                                                                                                                              |
| Verbeterronde stap 10 — variabele ELM (O13)                      | **Gedaan** (O13; `test_o13_…`; hub formats/eigen-partituur-svg).                                                                                                                                                                                              |
| Eigen formatpagina O\*                                           | **Gedaan** — [formats/eigen-partituur-svg.md](../formats/eigen-partituur-svg.md).                                                                                                                                                                             |
