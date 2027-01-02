# Syntax (draft)

**Status:** draft v0.

Deze pagina beschrijft de **canonieke schrijfvorm** van mvsa. Een kuiser mag
eenvoudige afwijkingen herstellen; de parser mag tolerant zijn, maar tools die
canonieke output schrijven volgen deze regels.

## 1. Bestand

Een mvsa-bestand is UTF-8-tekst. Lege regels en commentaar zijn toegestaan waar
hieronder aangegeven.

| Soort regel  | Vorm                                                                                 |
| ------------ | ------------------------------------------------------------------------------------ |
| Commentaar   | Regel die (na optionele spaties) begint met `#`, of een HTML-commentaar `<!-- … -->` |
| Directive    | Regel die begint met `@` (zie [Keywords](keywords.md))                               |
| Sectiekop    | `@sectie` + spatie + id                                                              |
| LSATB-inhoud | Begint met een [regelidentifier](#regelidentifier)                                   |

## 2. Regelidentifier

```text
regelidentifier ::= stemidentifier [ EHM ] ":"
stemidentifier  ::= [A-Za-z0-9_-]+   (* laatste teken mag geen "_" of "-" zijn *)
```

Het deel vóór de eerste `:` op de regel is de regelidentifier-prefix. De parser
kiest de **langste** suffix van die prefix die een geldige [EHM](@) is; de rest
is de stemidentifier. Blijft er geen geldige EHM-suffix over, dan is de hele
prefix de stemidentifier (geen EHM).

| Voorbeeld   | Stemidentifier | EHM  | Rol                         |
| ----------- | -------------- | ---- | --------------------------- |
| `L:`        | `L`            | —    | Lyrics                      |
| `L1:`       | `L1`           | —    | Lyrics                      |
| `lyrics:`   | `lyrics`       | —    | Lyrics (begint met `l`)     |
| `S:`        | `S`            | —    | Stem, **absolute** stijl    |
| `S-:`       | `S`            | `-`  | Stem, **relatieve** stijl   |
| `T\6:`      | `T`            | `\6` | Stem, relatief + beginanker |
| `cantus:`   | `cantus`       | —    | Stem, absoluut              |
| `S1/:`      | `S1`           | `/`  | Stem, relatief              |

**Lyrics vs. stem:** begint de stemidentifier met `L` of `l`, dan is het een
lyrics-regel; anders een stemregel. Elke id die met `l`/`L` begint telt dus als
lyrics (`lyrics:`, `la:`). Een EHM in de regelidentifier van een lyrics-regel
(`L/:`) is een **fout**.

**Hoogtestijl (stemregel):**

- **met** EHM in de regelidentifier → relatieve (vsa-achtige) stijl; die EHM is
  het **beginanker** van de stem (zelfde rol als `@start` voor die stem);
- **zonder** EHM → absolute stijl (do-re-mi of a–g).

Op de regel zelf mogen hoogte-tokens nog mixen (EHM én laddergraden als ankers);
de identifier zet alleen de default/start. Zie
[Semantiek — absolute en relatieve hoogte](semantics.md#absolute-en-relatieve-hoogte).

**Stemnamen.** De naam van een stemregel begint met `S`, `A`, `T` of `B`
(hoofdletter). Die eerste letter bepaalt de notenbalk: `S` en `A` op de
bovenste, `T` en `B` op de onderste. Een andere eerste letter (`cantus:`) is
voorlopig een **error** (`MVSA-STEM-LETTER`): niet omdat de naam fout is, maar
omdat niet bekend is op welke balk hij hoort. Langere namen zoals `Sop` of `Bas`
werken net als de letter zelf, ook in `@oct` (`B=-1` geldt ook voor `Bas`).

**Gesplitste stemmen.** Een stem splits je door een tweede stemregel met
dezelfde eerste letter te schrijven: `B` en `B2`, `S` en `S2`, enzovoort.

```text
L: Heer_ ont-ferm_ U__ ||
S: mi    mi  mi    mi  ||
A: do    do  do    do  ||
T: so    so  so    so  ||
B: do    do  so-   do  ||
B2: do    do  so-   do- ||
```

- De regel die alleen de letter heet (`B`) is de **lead**; heet er geen zo, dan
  is dat de eerste stem met die letter in het bestand. Elke andere regel met die
  letter is een eigen, extra stem (`B2`).
- Alle regels met dezelfde letter staan op **dezelfde notenbalk**: hoogstens
  vier stemmen per balk (`S` en `A` delen de bovenste, `T` en `B` de onderste).
- De extra stem zingt dezelfde tekst in hetzelfde ritme (de `L`-regel). Waar
  zij een toon langer aanhoudt dan de andere, schrijf je binnen het melisma
  `-` (zelfde toon).
- Schrijf de extra stem alleen in de systemen waar zij iets anders zingt. Waar
  haar regel ontbreekt, **zingt zij mee met de lead**: zelfde tonen, ook in de
  oefenspeler en de audio. In een systeem waar de regel wel staat, is zij
  volledig (alle maten van dat systeem).
- Een `-` aan het begin van een regel die na zo'n gat terugkomt, is de toon die
  zij het laatst met de lead meezong.
- Een stem die echt moet zwijgen schrijf je met `r`; weglaten is niet zwijgen.
- De lead zelf mag niet ontbreken (`MVSA-STEM-LEAD`).
- `@oct` en `@taal` van de letter gelden ook voor de extra stem.
- Partituur (SVG) en oefenspeler: gelijke toon is een nootkop, elke stem is in
  de speler apart te kiezen ("Bas 1", "Bas 2"), en de inzet noemt elke stem.
  `mvsa vsa --voice B2` haalt de extra stem eruit.
- `mscz mvsa` / `mxl mvsa` kunnen een partituur met gesplitste stemmen niet
  terug inlezen.

Meer dan vier stemmen op een balk (in het hele bestand) is een **error**
(`MVSA-STEM-SPLIT`).

Het laatste teken van de stemidentifier mag geen `_` of `-` zijn, zodat `S-:`
eenduidig “stem `S` + EHM `-`” is (niet stem-id `S-`). Ongeldig: `S_:`.

Na de dubbele punt volgt inhoud (hoogte- of lyrics-tekst), voorafgegaan door
optionele spaties.

## 3. LSATB-systeem

Een **LSATB-systeem** is een aaneengesloten reeks inhoudsregels die elk met een
regelidentifier beginnen. Tussen de identifier-regels van **hetzelfde** systeem
mag alleen `#`-commentaar (geen lege regels).

Een **lege regel** (alleen spaties/tabs, of helemaal leeg) **eindigt** het
lopende LSATB-systeem. Daarna mag een nieuw systeem beginnen, of iets anders
(`@`-directive, `#`-commentaar, HTML-commentaar, …). De **canonieke**
scheiding tussen vscode-systemen is die lege regel; `@---` is optioneel
(vooral met commentaar erna).

Tussen twee systemen van **dezelfde sectie** mogen verder:

- lege regels (één of meer);
- `#`- of HTML-commentaar;
- directives (`@do`, `@mode`, `@oct`, `@title`, `@tekst`, `@---`, …).

Canoniek staan de LSATB-regels van één systeem **direct onder elkaar** (geen
lege regels ertussen; zo schrijft tooling bij genereren / normalize).

Een systeem:

1. bevat minstens één lyrics-regel of stemregel (in de praktijk beide);
2. mag zijn regels in **elke volgorde** hebben; die volgorde mag per systeem
   verschillen en betekent niets (alleen meerdere lyrics-regels staan in elk
   systeem van een sectie in dezelfde volgorde);
3. bestaat uit een **geheel aantal maten**;
4. **eindigt** op elke LSATB-regel met `|` of `||` (of een specialisatie, zie
   hieronder).

Canoniek staan `|` / `||` / `|:` / `:|` / `:||` op **dezelfde kolomposities**
(zelfde maatgrenzen) op alle LSATB-regels van dat systeem. De kuiser mag ontbrekende
strepen op S/A/T/B aanvullen als minstens één LSATB-regel ze al heeft en de
plaatsing eenduidig is; anders is het een fout.

### Canonieke kolomuitlijning (LSATB)

De **standaardlayout** van een `.mvsa` (wat tooling schrijft bij genereren of
canonieke herschrijving, en wat in `examples/mvsa` hoort te staan) lijkt in de
editor onder elkaar. Per **maat**, binnen één LSATB-systeem:

1. Tel de **lengte-posities** op de lyrics-regel (L-stukken). Een recite-groep
   `( … )` telt als **één** positie; optionele ELM direct na `)` hoort bij die
   positie.
2. Op elke stemregel (S/A/T/B) staat voor die maat hetzelfde aantal
   hoogte-stukken, in dezelfde volgorde.
3. Voor elke positie *i* deelt de **anker-kolom** (0-based tekenpositie op de
   regel, ná de marker en de spatie na `:`) mee:
   - op L: de eerste letter van de lettergreep; bij een woordstreepje vóór de
     lettergreep (`-li`) de letter na dat streepje; bij recite het teken `(`;
   - op elke stemregel: het **eerste teken** van het bijbehorende hoogte-stuk
     (`fa`, `mi&do&re&mi`, `f#4`, `/`, …).

4. **`&`-kolommen in melisma.** Als een L-positie één of meer `&` bevat
   (melisma-ELM’s), staan die `&`-tekens op **dezelfde kolom** als de
   bijbehorende `&` op S/A/T/B. Tooling vult slots met spaties tot de breedte
   van het breedste slot op die plek (vaak op L, soms op de stem), bijvoorbeeld
   `Heer_&_` naast `Bb  &/` of `hoor_  &~` naast `/&\`. **Spaties direct vóór
   of na `&`** (tussen ELM/hoogte-slots) zijn bewust toegestaan en
   **semantisch neutraal** — ze tellen niet als extra slot en wijzigen de
   duur/toon niet; ze bestaan alleen voor kolomuitlijning. Compacte handvorm
   (`ziel~&~`, `Bb&/`) blijft geldig; canonieke tooling mag padding schrijven
   (`ziel~  &~`, `Bb  &/`). Een leidend woordstreepje op L (`-neer_&_` na
   `wan-`) hoort bij de **lijm tussen posities**, niet bij de slotbreedte vóór
   `&` — anders schuift de stem-`&` één kolom te ver. Zonder `&` op L geldt
   deze regel niet.

5. Maatstrepen (`|`, `||`, `|:`, `:|`, `:||`) staan op **dezelfde
   kolomposities** op alle LSATB-regels van het systeem: na elke maat begint
   de streep in VSCode in dezelfde kolom. De standaardlayout vult spaties aan
   het eind van een maat zo nodig aan tot die strepen onder elkaar vallen.

In VSCode (vaste-breedteletter) staan die ankers én de maatstrepen dus **in
dezelfde kolom** op L, S, A, T en B. Spaties tussen posities (en vóór een
maatstreep) worden toegevoegd of weggehaald tot dat klopt. Woordstreepjes
blijven aan de lettergreep: canoniek `le-lu` (aanliggend). Als een stemtoken
breder is dan de lettergreep tot aan de volgende anker-kolom, komt er ruimte
*vóór* het streepje (`le -lu`), zodat stemtokens met spaties gescheiden blijven
en de ankers (eerste letters / eerste noottekens) toch onder elkaar staan.
Vermijd `le-  lu` (streepje direct gevolgd door spaties): die vorm leest de
parser als ELM `-` op “le”, niet als woordstreepje. Canoniek schrijf je
standaard-lengte op L als `~`, en een woordstreepje **direct vóór** de
volgende lettergreep — met eventuele spaties *ervóór* als de stemregels
meer breedte nodig hebben (`hei_&_&_  -li`, niet `hei_&_&_-li`).

```text
L: (Al-le-lu-ia, Al-le-lu-ia, Al)-le  -lu_&-&-&_         i_  a__  ||
S: fa                             so   mi&do&re&mi       fa  mi   ||
A: re                             re   do&fa-&si-&do     re  si-  ||
T: la-                            so-  so-&mi&so-&so-    la- so-# ||
```

Hier deelt `(` de kolom met `fa`/`re`/`la-`; de `l` van `-le` deelt de kolom
met `so`/`re`/`so-`; de `l` van `-lu_…` deelt de kolom met `mi&…` / `do&…` /
`so-&…`; en `||` staat op alle regels in dezelfde kolom. Omdat `so-` drie
tekens breed is, staat er ruimte vóór het woordstreepje (`le  -lu`), niet
eráchter.

`&`-align binnen één melisma-positie (regel 4), compact voorbeeld:

```text
L: Heer_&_  ver-hoor_  &~ ||
S: Bb  &/   /     &\\      ||
```

De `&` onder `Heer_` en onder `hoor_` staan in dezelfde kolom op L en S;
extra spaties zitten in het smallere slot vóór die `&`.

**Validatie** eist deze kolommen **niet**: alleen de positietelling telt
([Semantiek](semantics.md#sync-contract-lengte-posities)). Losse invoer mag
rompiger zijn; de kuiser mag normaliseren (`mvsa kuiser`). Gegenereerde
output en de voorbeelden in `examples/mvsa` volgen wél deze layout. Hulpje:
`python scripts/align_mvsa_columns.py examples/mvsa` (alleen kolommen; de
volledige kuiser-pipeline is `mvsa kuiser`).

## 4. Maatstrepen (en dubbele streep)

| Teken   | Betekenis                                                                 |
| ------- | ------------------------------------------------------------------------- |
| `\|`    | Einde van een maat (frase)                                                |
| `\|:`   | Begin herhaling (zoals in VSA/partituurpraktijk)                          |
| `:\|`   | Einde herhaling                                                           |
| `\|\|`  | Dubbele maatstreep (blad / pauze); **geen** einde van `@sectie`     |
| `:\|\|` | Dubbele maatstreep mét herhalingsteken; evenmin einde van named `@sectie` |

### Vaker dan twee keer herhalen (`:|<n>x`)

Direct achter `:|` of `:||` (zonder spatie) mag het aantal keren staan dat het
herhaalde stuk **in totaal** klinkt: `:|3x`, `:|4x`, `:||3x`.

```text
L: |: Hei -li -ge  :|3x
S: |: do  re  mi   :|3x
A: |: do  re  mi   :|3x
T: |: do  re  mi   :|3x
B: |: do  re  mi   :|3x
```

- Schrijf het aantal op **alle** regels van het systeem, ook op `L:`; anders
  meldt `mvsa validate` een fout.
- Het aantal is minstens 2. `:|2x` betekent hetzelfde als `:|`.
- Vanaf 3 staat het aantal op het blad boven de herhaalstreep (bijv. `3×`), gaat
  het als `times` mee in MusicXML en spelen de eigen audio en afspeel-MusicXML
  het zo vaak.
- Een eindanker komt erachter: `:|3xmi`.
- Binnen `@speelplan`-blokken blijft een herhaalstreep verboden; daar geef je
  het aantal door het blok vaker in het plan te noemen.

v0 vereist **geen** `\|\|:` of `:\|\|:` als overgang naar een volgende sectie.
Een nieuwe sectie begint altijd in een **nieuw** LSATB-systeem (nieuwe set
regels), zodat die gecombineerde tekens niet nodig zijn.

### Eindanker aan de maatstreep

Op een **stemregel** mag direct na een maatstreep (zonder spatie) een
**eindanker** staan: een [EHM](@) of een absolute laddergraad/toonnaam. Dat
anker telt **niet** als lengte-positie.

```text
maatstreep-met-anker ::= bar-token [ hoogte ]
hoogte               ::= EHM | laddergraad | toonnaam
```

| Schrijven | Betekenis                                                      |
| --------- | -------------------------------------------------------------- |
| `\|`      | Kale streep: **geen** hoogte-marker (geen check)               |
| `\|mi`    | Streep + absolute check: lopende toon moet `mi` zijn           |
| `\|/`     | Streep + EHM-check (zelfde EHM-inhoud als in VSA)              |
| `\|-`     | Streep + EHM `-` (verwachte ladderpositie 0 t.o.v. schrijf-do) |
| `\| mi`   | Spatie na streep: `mi` is een **gewoon** hoogte-stuk           |
| `\|\|fa`  | Sectie-eindestreep met absolute check                          |

Er is **geen** lege hoogte-marker (in VSA: `[:]`). Bij gebrek aan `[`…`:]`
betekent een kale maatstreep eenvoudig: geen anker.

**Semantiek:** een eindanker **checkt alleen**. Het zet de lopende toon niet
opnieuw (dat doet wel een EHM in de
[regelidentifier](#regelidentifier)). Mismatch → validate-error
(`MVSA-BAR-ANKER`). Details:
[Semantiek — ankers](semantics.md#ankers-zetten-vs-checken).

Op **lyrics-regels** horen geen eindankers; daar blijft de kale streep. Voor
sync van maatstrepen telt alleen het **bar-token** (zonder anker): `L` met `|`
en `S` met `|mi` zijn synchroon.

## 5. Sectie

Een **sectie** is de adresseerbare eenheid in een `.mvsa` (export
`--section`, bibliotheek-fragment `…@sectie-id`). Een bestand **zonder**
`@sectie` is **één** impliciete (anonieme) sectie. Speelblokken (`@blok`) zijn
**geen** secties — zie [Speelplan](speelplan.md).

### Begin

Een sectie begint aan het begin van een tekstregel die niet tot een reeds
begonnen sectie behoort, en wel met:

- een sectiekop `@sectie` *id*, of
- een regelidentifier (anonieme / impliciete sectie — geen named id).

```text
@sectie nl1
L: …
S: …
```

**Sectie-id:** vrije tekst (bijvoorbeeld `nl1`, `doxologie`, `"1e Megalinarion"`);
zie [keywords](keywords.md#sectie).
Alleen deze ids zijn geldig voor `--section` en voor een fragment achter `@`
in een catalogus-verwijzing. Een `@blok`-id (ook cijfer-ids zoals `1`) hoort
daar **niet**.

### Einde

Een **adresseerbare** sectie (`@sectie` *id*, of de ene impliciete sectie
zonder `@sectie`) eindigt alleen zo:

1. **Nieuwe `@sectie`:** de volgende `@sectie` *id* opent een nieuwe sectie.
   Alles sindsdien (ook systemen die op `||` eindigen) hoorde bij de vorige.
2. **Einde van het bestand (EOF):** de open sectie stopt.
3. **Fenced markdown:** sluiten van `::: mvsa-notatie` / `::: mvsa` …
   `:::` werkt hetzelfde als EOF voor de open sectie in dat blok.

**`||` / `:||` is geen sectiegrens.** Die dubbele streep blijft een
muzikale markering (dubbele maatstreep, pauze tussen antwoorden).
Tooling mag bij genereren nog steeds `||` aan het eind van een systeem
schrijven; dat splitst **geen** named `@sectie`.

**Speelblokken (`@blok`):** idem — `||` tussen systemen van één blok sluit
het blok niet; een nieuw `@blok` of EOF wel. Zie [Speelplan](speelplan.md).

### Meerdere systemen per sectie

Een lange sectie mag over meerdere LSATB-systemen worden gesplitst
(leesbaarheid in de editor). Elk systeem eindigt op een geldige maatstreep
(`|`, `||`, herhaling, …). Tussensystemen mogen op `||` eindigen zonder de
sectie te sluiten — handig bij litanie-antwoorden. Een volgende `@sectie`,
EOF of fence-`:::` beëindigt de open sectie.

Alle systemen in één sectie hebben dezelfde lyrics-regels. De volgorde van de
stemregels is vrij; een extra stem (`B2`) mag ontbreken en zingt dan
mee met haar lead (zie [regelidentifier](#regelidentifier)).

## 6. Lyrics-regel (L)

### Accolades: alleen voor een triool

In mvsa staan geen VSA-scopes `{…}` op de lyrics-regel. Duur hoort als ELM
achter de lettergreep of in melisma-slots.

De enige accolades op L zijn een **triool**: `3{` vóór de eerste positie van
de groep en `}` direct achter de laatste. De drie noten duren samen zo lang
als twee van dezelfde soort.

```text
L: Al-3{hei-li-ge} Moe-der Gods_&_ red_&_ ons__ ||
S: g  -     -  -   -   /   /    &\  \   &\  /     ||g
```

Hier zijn `hei-li-ge` drie kwarten in de tijd van twee tellen. Regels:

- alleen `3{…}` (andere getallen geven een fout);
- de groep blijft binnen één maat, niet in een recite `( … )` en niet in een
  andere triool;
- de duren in de groep zijn samen 3 gelijke gewone delen: `3{~ ~ ~}`,
  `3{. . .}`, maar ook `3{_ ~}` (twee + een kwart);
- een woordstreepje mag vóór of na `3{`: `Al-3{hei` en `Al 3{-hei` betekenen
  hetzelfde; kuiser schrijft `Al-3{hei`;
- de stemregels hebben geen accolades; hun slots horen gewoon bij de
  posities van L.

### Brokgrenzen (L-stukken)

Buiten een recite-groep begint een nieuw L-stuk na:

1. een **spatie**, of
2. een **lettergreepstreepje** `-` tussen lettergrepen, of
3. een **ELM** waarna meteen weer een letter volgt (`le.&.lu_` → `le.&.` en `lu_`).

`&` binnen een brok scheidt **slots** (melisma), geen nieuwe L-stukken.
Leestekens (`,` `.` `;` …) zijn **geen** L-stuk, ook niet met spaties eromheen.
Hetzelfde geldt voor **uitvoeraanwijzingen** (gesloten `[token]` op `L:`).
Actief o.a.: cesuur `[//]`, adem `[adem]`, fermata `[ferm]` (ná het L-stuk);
dynamiek `[p]`/`[mf]`/…, start cresc/dim, `[rit]`/`[atempo]` (vóór het
L-stuk); stop `[/cresc]`/`[/dim]` (ná). Die tellen niet mee in de sync —
zie [uitvoeraanwijzingen](uitvoeraanwijzingen.md). De dubbele maatstreep blijft
de beurt-/sectiegrens en is geen L-aanwijzing.

**Uitzondering — recite:** alles tussen `(` en `)` is **één** L-stuk / lengte-positie,
ongeacht spaties en streepjes erin. Zie [Reciteertoon](#reciteertoon).

### Canonieke woordstreepjes

Tussen opeenvolgende lettergrepen van **hetzelfde woord** staat altijd `-`
**direct vóór** de volgende lettergreep (`hei-li` of, bij extra kolombreedte,
`hei  -li`). Tussen het einde van een woord en het begin van het volgende
woord staat **geen** `-` (wel spatie en/of leesteken). Tussen die lettergrepen
mogen wel ELM’s, recite-haakjes, maatstrepen en leestekens staan.

**Hard streepje:** een orthografisch koppelteken dat in de lezersvorm moet
blijven (bijv. `mede-eeuwige`) schrijf je in de bron als `=` (`mede=eeuwige`
of `mede=eeu-wi-ge`). Export (SVG, MusicXML, `vsa text`) toont een gewoon
streepje; zachte lettergreepstreepjes verdwijnen in platte zoektekst, het
harde streepje niet.

De kuiser **collapse’t niet** `hei- li` → `hei-li`: dat zou ELM-duur
veranderen in een woordstreepje en bij lange melisma’s de align breken
(`hei_&_&_&_&_&_ -li` mag niet `hei_&_&_&_&_&_-li` worden). Bij
`hei- li` (streepje + spaties + letter) waarschuwt de kuiser met regel en
kolom: controleer of je een woordstreepje (`-li` / `  -li`) of duur (`~`)
bedoelde.

### Melisma (vorm A)

Meerdere slots op één lettergreep: één L-stuk met `&` tussen ELM-slots, bijvoorbeeld
`Ster~&~&~` of `God_.&_.`. Spaties rond `&` binnen dat L-stuk (of in het
bijbehorende hoogte-stuk) zijn toegestaan voor
[canonieke `&`-kolommen](#canonieke-kolomuitlijning-lsatb) en zijn semantisch
neutraal. In de canonieke **MSCZ**/MusicXML-export staat de lyric op de
**eerste** noot met een **extender** (`<extend/>`), zodat de zanger ziet hoe
lang de lettergreep aanhoudt.

### Reciteertoon

Een [reciteertoon](https://github.com/orthodox-ronl/bron/blob/main/docs/specs/terminologie.md)-run
staat tussen **ronde haakjes**:

```text
( tekst met - en spaties )ELM?
```

De hele groep is **één** lengte-positie (één hoogte-stuk per stem). Er is
**geen** leading `~` meer als recite-marker. Optioneel volgt **direct na** `)`
een ELM voor de duur van die positie.

| Onderdeel                     | Betekenis                                                                                                                                                                                                                            |
| ----------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `(` … `)`                     | Recite-run; spaties = woorden, `-` = lettergreepstreepjes; **geen** duur-/melisma-ELM op lettergrepen binnen de haakjes (`MVSA-RECITE-INTERIOR-ELM`)                                                                                 |
| geen ELM na `)` (of lone `~`) | Recite-standaardduur: **playback** = kwart per lettergreep; **MSCZ-print** bij `n ≥ 6` = 1–(n−2)–1 met breve-midden (zie [MSCZ-leesbaarheid](../formats/mscz-leesbaarheid.md)). Lone `)~` is invoer-tolerantie; canoniek = kale `)`. |
| ELM na `)` (`_`, `.`, …)      | Andere duur op de **hele** recite-positie (`(Zoon van God)_`). Melisma na lege recite: `()~&~&.…`                                                                                                                                    |
| `)-` + lettergreep            | **Woordstreepje** over de recite-grens (niet ELM-`-`)                                                                                                                                                                                |
| `~` elders op L               | Alleen **ELM-duur** (`hei~`, melisma-slots) — start **geen** recite                                                                                                                                                                  |

Kale ELM-`-` na `)` voegt geen nuttige duur toe t.o.v. de standaard (zelfde
kwart-duur als `~`). Zet een streepje **achter** de `)` alleen als het woord
doorloopt naar de volgende lettergreep: `(… Al)-le-…`. Schrijf **niet**
`(… Al-)` met een losse `-` vóór de `)` — die eindstreep wordt genegeerd.

#### Eenvoudige gevallen

```text
# Eén woord
L: (hei-li-ge) …

# Twee aparte recite-posities
L: (Al-le-lu-ia,) (Al-le-lu-ia,) …

# Meerdere woorden; langere duur met betekenisvolle ELM
L: (Zoon van God)_ …

# Recite, daarna gewone posities
L: (Al-le-lu-ia,) (Al-le-lu-ia,) al-le lu_&-&-&_ i_ a__ ||
```

#### Streepje binnen vs. achter `)`

```text
# Genegeerd: '-' vóór ')' zonder volgende lettergreep in de groep
L: (Al-le-lu-ia, Al-le-lu-ia, Al-) …

# Canoniek: woord loopt door ná de recite — streepje ACHTER ')'
L: (Al-le-lu-ia, Al-le-lu-ia, Al)-le-lu_&-&-&_ i_ a__ ||

# Zelfde doorloop, andere duur op de recite (ELM '_' na ')', dan streepje)
L: (Al-le-lu-ia, Al-le-lu-ia, Al)_-le-lu_&-&-&_ i_ a__ ||
```

| Schrijfwijze     | Effect                                                                      |
| ---------------- | --------------------------------------------------------------------------- |
| `(… Al-)`        | Eind-`-` in de groep: **geen** lettergreepverbinding, **geen** ELM (dood)   |
| `(… Al)-` alleén | Losse `-` na `)`: **woordstreepje zonder vervolg** — vermijd; geen ELM-duur |
| `(… Al)-le-…`    | Recite tot “Al”, daarna “le…” als **zelfde woord** (canonieke vorm)         |
| `heer (-lijkt…)` | Cadens/open, daarna recite: soft `-` **in** de haakjes (zelfde woord)       |
| `heer -(lijkt…)` | Zelfde als `(-lijkt…)`: `-` **vóór** het haakje (na een spatie) hoort bij het woord |
| `(… Al)_`        | Recite met duur `_` (halve); streepje hoort hier niet                       |

#### Interacties met `-` en ELM-`~`

| Schrijfwijze              | Betekenis                                                                 |
| ------------------------- | ------------------------------------------------------------------------- |
| `(hei)`                   | Recite op “hei”, standaardduur                                            |
| `hei~`                    | Lettergreep “hei” + ELM-duur `~` (**geen** recite)                        |
| `(hei-li-ge)`             | Recite; `-` binnen haakjes = lettergreepstreepje                          |
| `mede=eeuwige`            | Hard streepje (`=`); weergave/zoektekst als `mede-eeuwige`                |
| `Chris_-tus_`             | Twee lengte-posities; `-` tussen posities = zelfde woord                  |
| `(… voor) Chris_`         | Recite eindigt bij `)`; nieuwe positie (nieuw woord)                      |
| `(… Al)-le_…`             | Recite eindigt bij `)`; `-` = zelfde woord doorlopend                     |
| `(… aan_)`                | **Fout** (`MVSA-RECITE-INTERIOR-ELM`): ELM hoort niet in de haakjes       |
| `(… voor) Uw aan_…`       | Canoniek: `aan_` als aparte positie buiten de recite                      |
| `-` op de **stemregel**   | EHM “zelfde toon” — los van lyrics-haakjes                                |
| `=` op de **stemregel**   | Zelfde toon, **opnieuw aanslaan** (geen boog); ≠ hard streepje op L       |
| `so-` op de **stemregel** | Octaafsuffix — geen lettergreepstreepje                                   |

#### Randgevallen

```text
# FOUT: ELM op een lettergreep ín de recite (alle lettergrepen delen één duur).
L: (op-stij-gen voor Uw aan_)-ge_ …

# GOED: duur-ELM buiten de haakjes, of op de hele recite ná ')'.
L: (op-stij-gen voor) Uw aan_-ge_ …
L: (Zoon van God)_ …

# FOUT: zonder haakjes is dit geen recite; spaties maken aparte L-stukken.
L: Al-le-lu-ia, Al-le-lu-ia, …

# GOED: elke recite in eigen haakjes; cadens erbuiten.
L: (Al-le-lu-ia,) (Al-le-lu-ia,) al-le lu_&-&-&_ i_ a__ ||
```

```text
# GOED: grens is de `)`, niet een ELM midden in de tekst.
L: Komt_, (laat ons … voor) Chris_-tus_, ||

# GOED: langere recite-duur met ELM na de sluiting (_ / ., niet lone ~).
L: (Zoon van God)_ |
```

```text
# Non-interactie: ELM-`~` in een melisma is geen recite.
L: Ster~&~&~-ke_.

# Ambigu / vermijden: ELM-`-` vlak vóór een lettergreepstreepje.
# Schrijf liever ELM-`~` in het melisma: li~&~-ge  (niet li-&--ge).
```

Zie ook [Semantiek — pitfalls rond `~`](semantics.md#pitfalls-rond).

### ELM’s

De ELM-set volgt VSA 1.0 (`_`, `__`, `_.`, `-`, `~`, `.`, `..`, `-.`, `~.`,
samengesteld met `&`). Op de lyrics-regel betekent kale `-` **tussen letters**
een lettergreepstreepje; `-` **als ELM** staat in duurpositie (direct na de
lettergreep of na `&`). **Canoniek** schrijf je standaard-lengte op L als
`~` (niet als kale `-`), zodat `-` op L bij lettergrepen hoort. In **invoer**
blijft kale `-` als standaard-lengte geldig (o.a. in melisma-slots en in
samengestelde ELM’s zoals `-.`); de kuiser herschrijft eenduidige ELM-`-`
naar `~` en waarschuwt bij ambiguë gevallen. Direct na een recite-`)` is kale
`-` **geen** ELM maar een woordstreepje naar de volgende lettergreep; kies
voor duur `_`, `~`, `.`, `-.`, …

Leestekens mogen **achter** de lettergreep of **achter** de ELM staan en horen
bij de tekst van die lettergreep (`Komt_,`, `ia,`, `tus_,`). Binnen `(…)` horen
komma’s bij de lettergreep vóór de `)`. Een **zinspunt** schrijf je als
geëscapete punt `\.` (`schaamd_\.` of `eind\.`): een kale `.` is ELM-duur
(gestipte of verkorte noot), geen leesteken.

## 7. Stemregel

Op een stemregel staan alleen **hoogte-stukken** (of een rust-slot), gescheiden
door spaties:

- relatief (EHM): `/`, `\`, `-`, `/3`, `#\`, … — **unidirectioneel**
  (1 t/m 5 gestapelde tekens, of één teken met een getal vanaf 1). Mixen
  zoals `\/` of `/\`, en stapel met cijfer (`//3`), zijn **geen** EHM; een
  sprong groter dan 5 kan alleen met een cijfer (`/7`). Zie
  [Cijfervorm](../specification/syntax.md#cijfervorm);
- absoluut: laddergraden `do` `re` `mi` `fa` `so`/`sol` `la` `si`/`ti` en/of
  toonnamen `c`…`b`, `Bb`, `fis`, …;
- octaaf: suffix `-` / `+` / `-1` / `+2` / … of wetenschappelijk cijfer op
  toonnamen (`g3`, `bb4`);
- melisma: `a4&b4&c5` of `d4&-&-` (aanhouden / zelfde toon in volgende slots);
- **opnieuw aanslaan:** `=` — zelfde toon als het vorige slot, maar opnieuw
  gezongen (geen boog). Binnen een melisma: `b3&=` is twee noten B, `b3&-`
  is één aangehouden B. Bij een nieuwe lettergreep wordt de toon toch al
  opnieuw gezongen; daar is `-` canoniek. Semantiek:
  [Aanhouden of opnieuw aanslaan](semantics.md#aanhouden-of-opnieuw-aanslaan);
- **rust:** `r` of `R` — één slot zonder klinkende toon (duur via de L-ELM van
  dat slot). Mag alleen staan, of in een melisma: `f#4&r&r&r`. Niet hetzelfde
  als `-` (aanhouden). Semantiek:
  [Rusten op de stemregel](semantics.md#rusten-op-de-stemregel).

Of de regel **standaard** relatief of absoluut is, volgt uit de
[regelidentifier](#regelidentifier): met EHM (`S-:`) relatief + beginanker;
zonder EHM (`S:`) absoluut. Mix van EHM-stappen en laddergraden (ankers) op
dezelfde regel blijft toegestaan.

Geen lyrics en geen `_` / `.&.` op de stemregel — die horen in L.

`r` / `R` is **geen** laddergraad: `re` blijft «re»; alleen het losse token
`r` of `R` is rust.

`so` = `sol`; `si` = `ti`. Namen zijn hoofdletterongevoelig waar dat geen
toonnaam-conflicten geeft (`Bb` vs `b`).

### Kruis en mol

Chromatische verhoging of verlaging schrijf je met `#` (kruis) of `b` (mol).
**Niet** met `+` / `-`: die zijn op laddergraden en toonnamen **octaafsuffix**.

#### Laddergraden (do-re-mi)

| Vorm                         | Voorbeelden              | Betekenis                                       |
| ---------------------------- | ------------------------ | ----------------------------------------------- |
| `#` / `b` achter de graad    | `fa#` `do#` `mib` `sib`  | kruis of mol op die graad                       |
| `#` / `b` vóór de graad      | `#fa` `#do` `bmi`        | zelfde als achter de graad (VSA-EHM-herkenbaar) |
| met octaaf, kruis na graad   | `fa#-` `do#+` `sib-2`    | eerst voorteken, dan octaafsuffix               |
| met octaaf, kruis na octaaf  | `so-#` `la+#`            | eerst octaafsuffix, dan voorteken (ook geldig)  |

`so-#` en `so#-` betekenen dezelfde toon: sol, één octaaf omlaag t.o.v. het
schrijfoctaaf, mét kruis. Kies per frase één volgorde en blijf daarbij.

Nederlandse toonnamen (`fis` `bes` `cis` …) zijn een alternatief voor
`fa#` / `sib` / … en volgen dezelfde octaafregels (`fis-`, `bes-2`).

#### Toonnamen (a–g)

| Vorm        | Voorbeelden              | Betekenis                                                                 |
| ----------- | ------------------------ | ------------------------------------------------------------------------- |
| kruis / mol | `f#` `fb` `bb` `Bb` `c#` | voorteken direct op de letter                                             |
| + octaaf    | `f#-` `bb4` `c#-2`       | wetenschappelijk cijfer of suffix (`-`/`+`/`-2`) t.o.v. het do-octaaf     |

**Zonder cijfer** deelt a–g het **do-octaaf** van het schrijf-do
(`@do` + `@oct`): het halfopen interval vanaf do tot één octaaf hoger.
Bij `@do F4` is `c` = C5 (= so), niet C4. Dat is bewust dezelfde wrap als bij
doremi (`so`), zodat `fa`≡`bb` en `so`≡`c` pitch-equivalent blijven. De
wetenschappelijke C-wrap geldt **alleen** bij een cijfer (`c4` = C4, `c5` = C5)
en negeert `@oct`.

| Bij `@do F4` | Kale a–g | Met cijfer | doremi   |
| ------------ | -------- | ---------- | -------- |
| F4           | `f`      | `f4`       | `do`     |
| Bb4          | `bb`     | `bb4`      | `fa`     |
| C5           | `c`      | `c5`       | `so`     |
| C4           | `c-`     | `c4`       | `so-`    |

`b` / `B` alleen is de toonnaam **B** (Engels), niet Bes. Bes is `bb` / `Bb` /
`bes`.

Op EHM’s blijft `#\` / `b\` (en eventueel VSA-`+\`) het chromatische voorteken
vóór een relatieve stap — dat is geen laddergraad-syntax.

#### Wat niet mag (ook al is het “een toon”)

`#` / `b` mag alleen een **gangbare spelling** van een toon op of naast de
diatonische ladder in de actieve `@mode` opleveren. Een spelling die die ladder
ontwijkt of een bestaande laddertoon enharmonisch hernoemt, is een **fout**.

Voorbeelden bij `@mode major` (majeur-ladder vanaf `@do`):

| Schrijfwijze       | Waarom fout                                                                 |
| ------------------ | --------------------------------------------------------------------------- |
| `e#` / `E#` / `#e` | E♯ is enharmonisch F (= `fa` / `f` bij veel `@do`); geen eigen ladderplaats |
| `bc`               | geen geldig hoogte-token (plakt `b` en `c`); schrijf `bb`/`bes` of `c`/`do` |
| `cb` in majeur     | C♭ is enharmonisch B (= `si`/`ti` / `b`); geen gangbare majeur-spelling     |

In `@mode minor` bestaan verhoogde en verlaagde laddergraden ook, maar **op
andere treden** dan in majeur. Dezelfde letter+voorteken-combinatie kan daar
wél of juist níet kloppen — hangt van `@do` en de mineurladder af. Schrijf
chromatische tonen bij voorkeur als **laddergraad + `#`/`b`** (`si#`, `mib`)
zodat duidelijk is welke trede je bedoelt; vermijd “creatieve” enharmonieën
(`e#`, `cb`, …) die alleen via omweg dezelfde klank raken.

Validatie mag zulke spellingen als **error** melden zodra de modus bekend is;
export mag ze niet stilzwijgend “corrigeren” naar een andere trede.

## 8. Voorbeeld (één sectie, één systeem)

```text
@do G4
@mode major

@sectie voorbeeld
L: O   Hei_.-li~&~  -ge  God_.&_. | hei-li-ge Ster~&~&~-ke_. ||
S: f#4 g4    f#4&g4  a4  g4&a4    | b4  b4 b4 a4&b4&c5  b4   ||
A: d#4 e4    d#4&d#4 f#4 e4&f#4   | g4  g4 g4 f#4&g4&a4 g4   ||
T: b3  b3    b3&-    b3  b3&d4    | d4  d4 d4 d4&-&-    d4   ||
B: b2  e3    b2&-    b2  e3&f#3   | g3  g3 g3 d3&-&-    g3   ||
```

De anker-kolommen (eerste letter van elke L-positie / eerste teken van elk
hoogte-stuk) én de maatstrepen (`|` / `||`) staan op alle LSATB-regels in
dezelfde kolom; zie
[canonieke kolomuitlijning](#canonieke-kolomuitlijning-lsatb).