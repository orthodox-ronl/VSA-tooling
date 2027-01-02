# Changelog

## Onuitgebracht

- **Wijziging (`.mvsa`, `@`-regels):** elk argument mag tussen `"` of `'` staan (daarna is de rest commentaar) of zonder. `@sectie`- en `@blok`-ids mogen vrije tekst zijn, zoals `"1e Megalinarion"`. `@title` en `@tekst` zonder quootjes zijn geen fout meer.
- **Fix (`mscz mvsa`):** een lettergreep die op meer noten doorloopt, komt niet meer in een recitatief terecht; er staat `ne~&~` in plaats van `ne) ()`, en `mvsa mscz` zet er weer een boog boven.
- **Nieuw (`mvsa syllabify`):** staat een woord door zo'n melisma zonder koppelstreep in tweeën (`ne~&~ der-ge-daald`) en kent de woordenlijst het hele woord, dan vraagt syllabify of het streepje erbij moet.
- **Wijziging (`vsa syllabify`, `mvsa syllabify`):** elke keuze wordt meteen in het bestand geschreven, dus na Esc blijft alles bewaard. Na elke vraag wordt het bestand opnieuw gelezen: pas je het zelf aan en druk je Tab, dan blijft je wijziging staan en wordt die meteen gecontroleerd. Met `--dry-run` worden geen vragen meer gesteld.
- **Nieuw (`.mvsa`):** `@klank koor` laat `mvsa mscz` koorstemmen gebruiken in plaats van piano; `mscz mvsa` zet de regel zelf als de bron als koor klinkt.
- **Fix (`mscz mvsa`):** staan er meer dan twee stemmen op een notenbalk (akkoordnoten), dan komen ze nu allemaal mee (bijv. `S`, `A`, `A2`, `B`); voorheen viel een stem weg.
- **Fix (`mscz mvsa`):** het streepje van een woord dat in een recitatief over een maatstreep loopt, blijft staan (`(… sol-da) | (-ten …)`). `mvsa mscz` en de uitlijning lieten zo'n streepje ook vallen.
- **Wijziging (`mscz mvsa`):** `@tempo` is het tempo van de `.mscz` (zonder tempo-aanduiding: 120, zoals MuseScore afspeelt) in plaats van 131 of 181.
- **Fix (`mvsa mscz`):** tempo-woorden (`@tempo 72 "Andante"`, `[atempo]`) staan nu zichtbaar op het blad; `a tempo` speelde op 120 in plaats van het geldende `@tempo`. De metronoom (`= 72`) blijft onzichtbaar.
- **Fix (`mvsa mscz`):** bij `:|3x` en hoger staat het aantal (`3×`) boven de herhaling.
- **Fix (`mvsa mscz`):** titel en ondertitel stonden over elkaar; `@arrangeur` en `@vertaler` staan nu ook op het blad (onder componist en tekstdichter).
- **Fix (`.mvsa`):** een triool `3{…}` aan het begin van een latere maat gaf ten onrechte `MVSA-TRIOOL`.
- **Fix (`vsa syllabify`, en de automatische streepjes in `vsa validate`):** HTML-commentaar over meerdere regels werd als zangtekst behandeld, waardoor `-->` kon veranderen in `>` en alle tekst erna wegviel. Commentaar blijft nu ongemoeid.
- **Nieuw (`vsa validate`):** een commentaar zonder `-->` geeft `VSA-COMMENT-NOT-CLOSED` met het regelnummer. `VSA-TEMPLATE-TEXT-MAPPING` zegt nu in gewone taal of er geen zangtekst is, of hoeveel frasen er zijn en op welke regel elke frase begint.
- **Fix (`mvsa mscz|pdf|svg`, gesplitste stemmen):** waar een extra stem (`B2`) precies hetzelfde zingt als een andere stem op die balk, staat er nu één nootkop in plaats van twee.
- **Nieuw (`.mvsa`, gesplitste stemmen):** een tweede stemregel met dezelfde eerste letter (bijv. `B2`) is een eigen stem op de balk van die letter, in export, omzettingen, partituur-SVG en inzettonen; hoogstens vier stemmen per balk (`MVSA-STEM-SPLIT`). Voorheen werden zulke regels zonder melding samengevoegd.
- **Nieuw (`.mvsa`, gesplitste stemmen):** een extra stem (`B2`) hoeft alleen in de systemen te staan waar zij iets anders zingt; elders zingt zij mee met de lead (`B`). Ontbreekt de lead zelf, dan is dat een fout (`MVSA-STEM-LEAD`).
- **Nieuw (eigen muziekrenderer, O41):** tekent drie of vier stemmen op een balk; gelijke toon is een kop, gelijk ritme een stok of balk. Bestaande plaatjes veranderen niet.
- **Nieuw (`.mvsa`, stemnamen):** stemnamen als `Sop` en `Bas` werken nu ook in de partituur-export, en delen de `@oct`-waarde van hun eerste letter.
- **Wijziging (`.mvsa`, stemnamen):** de naam van een stemregel moet met `S`, `A`, `T` of `B` beginnen (`MVSA-STEM-LETTER`). `validate` keurde namen als `cantus:` eerder goed, terwijl de export ze weigerde.
- **Fix (eigen muziekrenderer, O7b):** een maat met een lange `@tekst` (bijv. `...` met meerdere regels) die over de volgende maten hangt, kreeg de hele tekstbreedte in zijn eigen maat, waardoor een maat met één noot erg breed werd en er te weinig maten in het systeem kwamen. De breedte wordt nu gerekend na de verdeling over systemen. Verandert alleen stukken met zulke teksten (in de bibliotheek: eucharistische canon 19a).
- **Nieuw (eigen muziekrenderer):** elke noot in het SVG heeft `data-q` en `data-dq` (begin en duur in kwarten binnen de maat), zodat de oefenspeler er zijn tijd op kan leggen.
- **Nieuw (eigen muziekrenderer, voor de oefenspeler):** `export_mvsa_to_eigen_svg(..., recite_per_lettergreep=True)` tekent elke lettergreep van een recite als eigen noot, zonder de S8-samenvouwing (breve + tekst). De oefenspeler speelt en toont per lettergreep een noot; elders blijft S8 gelden.

## 0.7.0 - 2026-12-15 - vaker herhalen (`:|3x`)

- **Nieuw (`.mvsa`):** `:|3x`, `:|4x`, ... (ook `:||3x`) laat een herhaald stuk zo vaak klinken; het aantal staat op alle regels van het systeem. Zie `specification-mvsa/syntax.md`.
- **Fix (`mvsa transpose` en `normalize`):** een leidende `|:` op de stemregels ging verloren.
- **Nieuw (eigen muziekrenderer):** bij een herhaling van meer dan twee keer staat boven de herhaalstreep groot en vet het aantal (bijv. 3×).
- **Wijziging (eigen muziekrenderer):** een partituur-SVG sluit voor de maat- en triool-cijfers niet meer het hele lettertype Edwin in, maar alleen de cijfers 0-9 (`VSA Maatcijfers`). Elk plaatje is daardoor ca. 160 kB kleiner; het beeld is gelijk.
- **Fix (eigen muziekrenderer):** een afwijkende `lyric_pt`/`cue_pt` liet lettermaten achter voor de volgende tekening in hetzelfde proces.
- **Intern en docs:** `eigen_svg.py` is opgedeeld in modules; het MSCZ-partituurcontract staat nu in deze repo (overgenomen uit VSA-demo).

## 0.6.0 - 2026-12-14 - syllabify voor Markdown

- **Nieuw (`vsa syllabify <bestand.md>`):** zet lettergreepstreepjes in de `::: vsa`-blokken van een Markdown-bestand (de rest blijft staan) en draait daarna `validate`.
- **Fix (`vsa validate <bestand.md>`):** de woordkeuze op een TTY werd niet in het bestand geschreven; nu wel, in het betreffende blok.
- **Fix (hulptekst `vsa mp3|ogg|wav`):** noemde nog MuseScore; standaard is de eigen audio-generator.

## 0.5.0 - 2026-12-12 - eigen audio-generator

- **Nieuw (`mvsa|vsa mp3|ogg|wav --engine eigen`):** eigen audio-generator zonder MuseScore (`vsa.audio_synth`). Leest noten en tempo uit de playback-MusicXML, voegt gebonden noten samen en mixt alle partijen als piano (samples uit `--klanken` of `VSA_KLANKEN_DIR`, anders een ingebouwde reserve-klank), op hetzelfde niveau (piek -12 dBFS) als de bestaande MuseScore-mp3's. Knippen en coderen (A5) blijft hetzelfde. **`eigen` is de default** (`--engine musescore` voor de oude route; bij een `.mscz`-bron blijft MuseScore nodig voor `.mscz` -> `.mxl`). Een opgegeven `--klanken`/`VSA_KLANKEN_DIR` zonder `salamander-grand-piano` geeft een fout; zonder samples klinkt een ingebouwde reserve-klank met een melding. Nieuwe afhankelijkheid: `numpy`.

## 0.4.0 - 2026-12-11 - eigen muziekrenderer, .mvsa-uitbreidingen, foutmeldingen

- **Fix (transliteratie Nederlands → Cyrillisch):** de uitzondering `den`→`дэн` gold ook voor de lettergreep `den` binnen een woord, zodat `gebeden` `хебедэн` werd. Nu geldt die alleen voor het losse woord `den`; binnen een woord (`{/ge}{/be_}den`, of lettergreep `den` met `syllabic` begin/middle/end) wordt het `ден`. Geldt voor `vsa svg --translit`, `--translit-alleen` en de translit-laag in MusicXML/MSCZ. De andere uitzonderingen (`Heer`, `Eer`, `en`, `Ky`, ...) blijven ook binnen een woord gelden. Gevolg in de catalogus: 58 `.vsa` en 71 `.mvsa` met `-den` in een woord krijgen een andere transliteratie.
- **Nieuw (`vsa svg --engine eigen --balken lettergreep|tel`, O40):** standaard balken zoals in traditionele zangmuziek: alleen noten op één lettergreep (melisma) krijgen een balk; een achtste met een eigen lettergreep krijgt een vlaggetje. `tel`: balken per tel. Ook het Noten-beeld van `.vsa`-stukken op de site gebruikt `lettergreep`. `mvsa svg` blijft per tel.
- **Fix (`mvsa svg --engine eigen`, O38):** na de eenstemmige standaardnotatie kreeg een meerstemmig stuk met een tie onder de alt of bas soms extra ruimte boven de tekst. Nu geldt O38 echt alleen eenstemmig; alle mvsa-beelden zijn weer gelijk aan ervoor.
- **Nieuw (`vsa svg --engine eigen`, O38):** eenstemmige standaardnotatie. Stokken volgen de middelste lijn (eronder omhoog, erop of erboven omlaag; een balkgroep volgt de noot die het verst van de middelste lijn ligt), en melismabogen en ties staan aan de kant van de noten, tegenover de stokken (`--bogen standaard`, nu default; `--stokken standaard|omhoog`). `onder`, `auto` en `boven` blijven. Ook het Noten-beeld van `.vsa`-stukken op de site gebruikt dit. De bogenregel heet nu O38 (was per ongeluk een tweede O37).
- **Nieuw (`vsa svg` en `mvsa svg --engine eigen --systemen N`, O39):** zoekt zelf de regelbreedte waarbij het stuk N systemen (notenbalkregels) krijgt.
- **Fix (`.vsa` → `.mvsa`, `.vsa` → eigen partituur):** een achtste uit de VSA (`{/het.}`, `{/&\rei.&.}`) werd in de `.mvsa` als `~` geschreven, en dat is een kwart. Nu `.` (achtste) en `..` (zestiende). Gevolg in de catalogus: 3 `.vsa.mvsa` krijgen achtsten in een melisma (kondak dinsdag toon 3 hemelum, kondak en tropaar zondag toon 3 groningen); `vsa svg --engine eigen` en het Noten-beeld op de site tonen achtsten.
- **Wijziging (`.vsa` → eigen partituur):** elke bronregel blijft een eigen maat, maar korte maten komen samen op één regel (systeem) als ze passen.
- **Nieuw (`vsa svg --engine eigen --bogen onder|auto|boven`, O38):** bij een eenstemmig stuk staan melismabogen standaard onder de noten (`onder`); de tekst schuift zo nodig omlaag. `auto`: onder als het past, anders boven. `boven`: altijd boven. Ook `export_vsa_to_eigen_svg` (en dus het Noten-beeld van `.vsa`-stukken op de site) gebruikt voortaan `onder`.
- **Nieuw (`vsa svg --engine eigen`):** `vsa svg` tekent een `.vsa` nu ook als eenstemmige partituur met de eigen muziekrenderer (`--view notes` of `vsa-notes`, `--system-width`, translit). Sibling `<naam>.vsa.eigen-notes.svg` of `.vsa.eigen-vsa-notes.svg`; geen products-meta. Zonder `--engine` blijft `vsa svg` de VSA-notatie tekenen (`.vsa.svg`).
- **Fix (`.mvsa` → MusicXML/MSCZ/Score-IR, K4; eigen muziekrenderer, O1):** een woord dat over een maatstreep doorloopt (`Al | -hei`, `bar | -men`) kreeg geen streepje: de laatste lettergreep vóór de maatstreep werd `single` of `end`. Nu kijkt de export ook naar de eerste lettergreep van de volgende maat en het volgende systeem (`Al` = `begin`), en tekent de muziekrenderer het streepje naast de maatstreep, of aan het eind van de regel.
- **Nieuw (`.mvsa`, triool):** op de L-regel maakt `3{…}` van de posities ertussen een triool: drie noten in de tijd van twee (`Al-3{hei-li-ge} Moe-der`). Doorgevoerd in validate (`MVSA-TRIOOL`), MusicXML (partituur en playback, `time-modification`; `<divisions>` blijft 4 zonder triool), MSCZ (`<Tuplet>`), Score-IR (`duration.tuplet`), de eigen muziekrenderer (juiste tijd, haak met `3`) en kuiser (laat `3{…}` staan; schrijft `Al-3{hei`). De import uit MSCZ/MXL maakt nog geen `3{…}`.
- **Fix (`mscz mvsa` / `mxl mvsa`, tekst):** de import plakte een woord aan het vorige vast terwijl de bron daar een woordgrens had: een los beginletter-stukje na een afgesloten woord (`der` + `U` werd `derU`, `Gij` + `e` werd `Gije`) en een woord met hoofdletter in een recite (`(Al-hei-li-ge-Moe)`, `(hei-li-ge-On)`). Nu: `On-der U-we`, `Gij e-nig`, `(Al-hei-li-ge Moe)-der`, ook `U o-ver` en `taj-no o-bra-zoe-joe-tsje` in de catalogusbronnen.
- **Nieuw (`.mvsa`):** stemslot `=` betekent "zelfde toon, opnieuw aanslaan". Binnen een melisma wordt zo'n noot nooit samengevoegd met de vorige en krijgt geen boog; `-` blijft aanhouden. `mscz mvsa` / `mxl mvsa` schrijven `=` waar de bron op dezelfde toon geen boog heeft (Feofan 19a, tenor maat 9 en 32). `=` op de L-regel blijft het harde streepje.
- **Fix (`.mvsa` → MusicXML/MSCZ, K3/K4):** een eenlettergrepig woord met melisma (`uw`, `en`, `recht`, `Zoon`, ...) kreeg `syllabic` `begin` en toonde daardoor een los streepje naar het volgende woord (`uw - ge`). Het blijft nu `single` met een verlengstreep.
- **Fix (`.mvsa` → MusicXML/MSCZ, M5a/S13):** past een aangehouden melisma op dezelfde toon niet in één nootwaarde, dan volgen de stukken nu de slots uit de `.mvsa` (het ritme van L/S), in zo min mogelijk stukken. Voorheen kwam de grootste waarde altijd eerst, waardoor bijvoorbeeld achtste + halve een halve + achtste werd (Feofan 19a, tenor maat 9). In de playback-MXL (Coria) blijven bogen weggelaten, zoals afgesproken.
- **Fix (`mscz mvsa` / `mxl mvsa`):** alt, tenor en bas worden op tijd uitgelijnd tegen de sopraan: elk `&`-slot krijgt de toon die op dat moment klinkt. Voorheen werden de slots naar verhouding van de notenlengte verdeeld, waardoor bijvoorbeeld een tenor-kwart onder vier achtsten maar een achtste duurde en de bas aan het eind van de maat een achtste "erbij" kreeg (Feofan 19a, maat 5 en 9). Wisselt een onderstem midden in een sopraan-slot, dan splitsen alle stemmen op dezelfde tijdstippen.
- **Nieuw (`mscz mvsa` / `mxl mvsa`):** teksten boven de balk (StaffText/SystemText, MusicXML `<words>`) worden `@tekst "..."` (een per regel; een regel die met `...` begint, komt bij de vorige in dezelfde `@tekst`, zodat het weer op `...` gesplitst kan worden) boven het systeem waarin ze staan; dubbele maatstrepen delen het stuk in secties `@sectie s1`, `s2`, ...
- **Fix (kuiser):** een `@sectie` tussen twee systemen kreeg bij elke kuiser-run een extra lege regel ervoor; kuiser is daar nu idempotent.
- **Nieuw (speelplan, fase 2d):** een speelplan dat een herhaling met 1e/2e keer combineert met een D.S./D.C. al Fine (zoals `nls-1, nls-2, ksl, nls-1, nls-2, doxologie, nls-2, ksl`) krijgt nu een compact blad: herhalingsteken, volta's, Segno, Fine en D.S. al Fine, in plaats van het hele plan uitgeschreven (`match_volta_ds_al_fine`, navigatiesoort `volta_ds_al_fine`). Bestaande losse patronen (volta, herhaling, D.S., Coda) behouden hun vorm; het afspelen (MXL playback) is onveranderd.
- **Nieuw (eigen muziekrenderer, O35/O36):** een `.vsa` wordt rechtstreeks eenstemmig getekend (`export_vsa_to_eigen_svg`): één balk, een regel per bronregel, `refrein` en strofenummers boven de balk. Geen MusicXML-omweg, geen verzonnen stemmen, geen MuseScore.
- **Fix (foutmeldingen):** `mvsa validate` en de andere `mvsa`-commando's tonen een diagnose als `pad:regel:kolom: CODE`, met de uitleg ingesprongen en de bronregel met ^ eronder; een waarschuwing krijgt " (waarschuwing)" achter de code (contract F1-F3).
- **Fix (foutmeldingen):** `vsa validate` en de template-fouten tonen `pad:regel:kolom: CODE`, daaronder de uitleg, `Oplossing:` en `Meer uitleg:` (contract F1-F4); het woord `ERROR:` en de losse `Hint:`/`Zie:` zijn vervallen. Een waarschuwing zegt dat achter de code.
- **Fix (foutmeldingen, K1):** `path_label` kort het cataloguspad niet meer in; het pad in een melding is volledig en aanklikbaar. Op een terminal (niet bij `NO_COLOR`/CI) is het voorste deel gedimd en het korte deel opvallend gekleurd.
- **Fix (foutmeldingen):** `emit_cli_error` schrijft `Oplossing:` in plaats van `Hint:` (contract F4); de losse `ERROR:`-regels bij `products` en `mvsa`-omzettingen gebruiken dezelfde meldingsvorm.
- **Besluit (Score-IR):** `score-ir` is geen standaardproduct meer. `{straat} products` maakt de Score-IR tijdelijk om `from-ir` te schrijven en bewaart hem niet; de key staat niet meer in `products-meta.json` (een oude key wordt bij `products` weggehaald, het bestand blijft staan). Het commando `{straat} score-ir` schrijft het bestand nog wel, zonder meta-registratie.
- **Nieuw (eigen muziekrenderer, O7a):** een `@tekst` van meer regels klapt in tot één regel als die past, ook als hij doorloopt in de volgende maten van het systeem zonder eigen `@tekst` (zoals OSMD deed); anders blijven het twee regels.
- **Besluit (fase 4):** de eigen muziekrenderer (`mvsa svg --engine eigen`) vervangt OSMD als scherm. Verwijderd: `mvsa svg --engine osmd`, `scripts/osmd-svg` (Node), `vsa.osmd_svg`, de OSMD-toetsbestanden onder `examples/bug-cases/corib/` en het plan `osmd-s8-recite`. Het S8-recite-beeld staat nu in `docs/formats/eigen-partituur-svg.md` (§Recite) met een test. De lettertypen staan in `assets/fonts/source-sans-3/`. De from-ir MusicXML blijft (bron van de Inzet-knop) en is byte-identiek.
- **Nieuw (foutmeldingen):** contract F1-F10 voor meldingen aan de beheerder en module `vsa.vangnet` (geen traceback, Ctrl+C, Nederlandse commandofouten). `vsa`, `mvsa`, `mxl`, `mscz` en `markdown` gebruiken het vangnet.
- **Fix (Score-IR):** uitvoeraanwijzingen (cesuur, adem, fermate, dynamiek, cresc/dim, rit./a tempo, sprongtekens) gingen verloren bij het samenvoegen van noten; ze staan nu in de Score-IR en in de from-ir MusicXML. De MuseScore- en Coria-export veranderen niet voor bestaande bronnen.
- **Nieuw (Score-IR):** maatveld `tempo` uit `@tempo`.
- **Nieuw (voorbeelden):** testbladen `examples/mvsa/schilder-*.mvsa`.
- **Nieuw (eigen muziekrenderer, O26–O33):** `mvsa svg --engine eigen` tekent in de beelden `notes` en `vsa-notes` dynamiek, haarspelden, fermate, cesuur, adem, `rit.`/`a tempo`, tempowoord, segno, coda, sprongteksten en volledige voltahaken; `@tekst` schuift omhoog in plaats van door een boog of teken te lopen.
- **Fix (eigen muziekrenderer, O34):** het zangteken aan het begin van een tweede volta en van de coda telt vanaf de toon die dan echt voorafging.

## 0.3.0 - 2026-12-02 - catalogus-code in tooling, nieuwe CLI-namen, MVSA-verbeteringen

- **Fix:** een kruis of mol in een beginmarkering (`[b/:]`), rechterzijde van een overgang of `.mvsa`-beginanker klinkt nu ook in MusicXML, audio en stanza-export; eerder klonk de begintoon zonder voorteken.
- **Nieuw:** `.vsa` accepteert de cijfervorm `/n` en `\n` (`/3` = `///`, `\5` = `\\\\\`), in zangelementen, markeringen en overgangen. Sprongen groter dan 5 kunnen alleen zo en staan in de SVG als één streep met het getal. `vsa format` schrijft `/1`–`/5` om naar gestapelde tekens.
- **Gewijzigd (breaking):** `//3`, `/0` en meer dan 5 gestapelde tekens zijn fouten, in `.vsa` en `.mvsa`. Een cijfer direct achter `/` of `\` in `{…}` hoort voortaan bij de hoogte (`{/6e}` was één stap met tekst `6e`).
- **Fix (`mvsa vsa`):** sprongen groter dan 5 gaven ongeldige `.vsa` (`//////`); nu `/6`.
- **Opruimen:** `docs/history/`, `examples/spikes/`, `examples/edge-cases/`, `examples/site-demo-invalid/` en enkele eenmalige scripts verwijderd (staan in de git-geschiedenis); `.formule.mvsa` (formules om `.mvsa` te maken, zelf geen `.mvsa`) heet nu `.mvsa-formule.txt`.

- **Fix (`mvsa vsa`):** noten zonder tekst (`()`) horen bij de voorafgaande lettergreep, ook over een maatstreep; `Al-le-(lu-ja` blijft één woord; geen `*` midden in een woord; duidelijke melding als de sopraanstem ontbreekt.
- **Fix (`mvsa vsa`):** een tekstpunt (`\.`) en ander leesteken komt nu achter de scope (`{\na_}.`); de slotmarker klopt met de laatste toon (was altijd `[:]`); grote sprongen worden als `////` geschreven; een harde koppeling `=` blijft staan.
- **Gewijzigd (conversies):** `mvsa vsa` en `vsa mvsa` weigeren een ongeldige invoer, en `mvsa vsa` meldt een ongeldige uitvoer (exitcode 1). Overslaan kan met `--allow-noncanonical`.
- **Fix (conversies):** `@taal` gaat mee bij `vsa mvsa` (`.vsa` → `.mvsa`) en `mvsa vsa` (`.mvsa` → `.vsa`).
- **Fix (vsa `@taal`):** in `.vsa` werd de regel `@taal xx` als gezongen tekst op de SVG getoond; nu niet meer. Een passage in een andere taal (`ro`, `el`, …) krijgt ook in `.vsa` geen transliteratie en geen streepjescontrole, en `vsa format` laat de `@taal`-regel op een eigen regel staan.
- **Fix (kuiser):** `vsa kuiser` en `mvsa kuiser` zetten een meertalige `taal: [nl, ro]` terug naar één taal; de lijst blijft nu behouden.
- **Verwijderd (breaking):** de oude namen `nls`/`ksl` voor de transliteratie-richting: `--translit-modus` kent alleen `latn` en `cyrl`, en `vsa.transliterate.translit_modi_for_source` is vervangen door `translit_schriften_for_source`. De taalcode `ksl` (`@taal`, `taal:`, `--lyrics-lang`) verandert niet.
- **Opruimen (migratie stap 10):** losse hulpbestanden uit de repo-root verwijderd (`_fix_tests2.py`, `README-step102.md`, `README-step65-addendum.md`, `.tmp-bron-specs/`); de inhoud was historisch en staat in `docs/history/`.
- **Nieuw:** `vsa taal` vult of controleert `taal` in de frontmatter; conversies naar `.vsa`/`.mvsa` vullen een ontbrekende taal zelf in.
- **Nieuw:** transliteratie heet naar het schrift: `--translit-modus latn|cyrl` (bestanden `.translit-latn.svg` / `.translit-cyrl.svg`). De oude namen `nls`/`ksl` werken voorlopig nog.
- **Gewijzigd:** in Coria-oefenbestanden heten gemaakte transliteratiepartijen `(nl, cyrl)` of `(ksl, latn)`.
- **Docs:** normpagina [taal en schrift](docs/formats/taal-en-schrift.md) en agentregel.

- **Fix (products-meta):** `write_meta(merge=True)` gooide de andere product-keys weg als de bestaande sidecar nog schema 2 was (alleen schema 3 werd samengevoegd); nu worden schema 2 en 3 samengevoegd en schema 2 zo opgewaardeerd. Gaf in de bibliotheek `meta-missing` na `fix`.
- **Nieuw:** `vsa.products_meta.drop_product_keys` haalt product-keys uit de meta zonder iets anders te wijzigen (voor opgeruimde transliteratiebestanden).
- **Fix (translit):** een passage in een andere taal (`@taal ro`, `el`, …) werd met de Nederlandse regels naar Cyrillisch omgezet; die krijgt nu geen transliteratie.
- **Fix (translit):** `Kyrie` werd `Кй-ри-е`; nu `Ки-ри-е`.
- **Nieuw:** `vsa.transliterate.translit_modi_for_source` bepaalt uit de gezongen tekst welke transliteraties een bron nodig heeft (stemregels en commentaar tellen niet mee).
- **Nieuw (migratie stap 6, products-meta schema 3):** de sidecar bewaart een invoer-vingerafdruk (`invoer`: bron, de woorden die de bron zingt met hun vorm in de woordenlijst, template van een `.vsa`, recept-versie). `freshness()` meldt voortaan *wat* veranderde ("woordenlijst: een gebruikt woord is veranderd", "recept 1 -> 2"). Een ander woord in de woordenlijst maakt alleen producten verouderd die dat woord gebruiken. `freshness()` blijft standaard (`invoer="los"`) alleen op de bron-hash letten; `freshness(bron, invoer="streng")` vergelijkt de hele invoer, eist schema 3 en `upgrade_meta(bron)` zet schema 2 om als alles nu `ok` is. Nieuwe hulp: `vsa.syllable_dictionary.lyrics_lang_scope`. Recept-versie ophogen (`RECEPT_VERSIE`) in dezelfde PR die een export bewust wijzigt. Zie `docs/formats/products-meta.md`.
- **Nieuw (validate):** met `VSA_VALIDATE_NO_REWRITE=1` herschrijft `vsa validate` / `mvsa validate` bronnen niet meer stil (`*-SYLLABIFY-APPLIED`); afwijkingen van de woordenlijst blijven gewone fouten. Bedoeld voor CI, zodat een gewijzigde woordenlijst niet pas na het valideren tot een verouderd product leidt. Lokaal verandert er niets.
- **Nieuw (woordenlijst):** `#`-commentaar tussen de woorden van `syllable_dictionary.*.txt` blijft bij het eerstvolgende woord staan als het bestand wordt gesorteerd (voorheen ging het verloren). Commentaar onderaan het bestand, zonder woord eronder, blijft niet bewaard.
- **Fix (mvsa svg/mxl-partituur):** in recite (`(Uw Naam wor-de ge-hei-ligd)`) kwamen de lettergreep-streepjes niet in de partituur-SVG: R8 verborg ze doelbewust. Contract herzien: een partituur-SVG toont **alle** streepjes (ook binnen recite); alleen de `.vsa.svg` laat ze weg. Producten moeten opnieuw gegenereerd worden (`products --force`).
- **Nieuw (vsa svg):** de SVG wordt na het tekenen bijgesneden tot de getekende inhoud (rand 6 links/rechts, 4 boven/onder). Lege rijen of commentaar boven de notatie geven geen witruimte meer. Uit te zetten met `rendering.svg.trim = false`; zie `docs/formats/vsa-svg.md`. Bestaande svg's worden korter; daarmee verandert de `scale` in gegenereerde markdown mee.
- **Fix (syllabify):** een regel die met `#` begint (broncommentaar) kreeg streepjes (`over` werd `o-ver`) als er in dezelfde passage geen `<!--` stond. `#`-regels blijven nu altijd onaangeroerd, bij `syllabify` en `--unsyllabify`.
- **Nieuw (vsa mvsa):** valideert de zojuist geschreven MVSA; bij errors worden die met bestand/regel/kolom gemeld en eindigt het commando met exitcode 1 (bestand blijft staan).
- **Fix (vsa mvsa):** een `_` achter een recite-lettergreep in de VSA-tekst (`{/ver}hoor_`, `tot_`) kwam binnen de haakjes terecht (`(ver-hoor_)`, fout `duur-/melisma-ELM binnen recite-haakjes`). De ELM staat nu ná `)`: `(ver-hoor)_`.
- **Fix (vsa mvsa):** `template:` in de frontmatter van de `.vsa` wordt gebruikt (CLI `--template` wint nog steeds). Voorheen gaf `soort`+`toon` met meerdere formules (bijv. tropaar toon 4: groningen/hemelum) `TEMPLATE-SELECT-AMBIGUOUS`, ook als de .vsa de template al noemde.
- **Fix (mvsa validate):** een maatstreep gevolgd door een Unicode-spatie (bijv. U+2006, gebruikt om Cyrillische lyrics uit te lijnen) werd als eindanker gelezen (`MVSA-BAR-ANKER`); nu geldt elke witruimte als spatie.
- **Fix (mvsa):** `heer -(lijkt …)` (streepje vóór het haakje) werd stil genegeerd; het telt nu als `heer (-lijkt …)`: de recite zet het woord voort (`ver-heer-lijkt`). Gevolg: ook in MusicXML/MuseScore loopt het woord door.
- **Fix:** de interactieve vraag bij een onbekend woord noemde de láátst gecontroleerde lijst (bijv. `syllable_dictionary.ksl.txt` bij het Latijnse `Ky-ri-e`). De vraag noemt nu de lijst die bij het schrift van het woord hoort; het toevoegen zelf schreef al naar de juiste lijst.
- **Nieuw:** `@taal xx` voor passages in een taal zonder woordenlijst (`@taal ro`, `@taal el`, …; 2–3 kleine letters). In `.mvsa` accepteert de bestaande sticky `@taal` nu ook zulke codes (voorheen `MVSA-TAAL`); in `.vsa` kun je `@taal xx` als regel in de tekst zetten. Woorden in zo'n taal worden niet tegen de woordenlijst gecontroleerd en niet door `syllabify` aangepast. `@taal auto` zet de herkenning op schrift (nl/ksl) weer aan. Zie `docs/formats/syllabificatie.md`.
- **Fix:** ook een regelbegin direct na een scope is een woordgrens in de woordenlijst-controle (`be{\vrijd_}⏎en` werd het "woord" `be-vrijd-en`).
- **Fix:** de woordenlijst-controle plakte woorden over een regeleinde heen aan elkaar (`{/mij_},` + volgende regel `{/ver}{hoor_}` werd het "woord" `mij-,-ver-hoor`). Een regeleinde na lyric-tekst is nu altijd een woordgrens.
- **Nieuw (migratie stap 7):** `vsa.syllabify.hyphenate_token_parts` (lettergrepen van één lyric-token uit de canonieke lijst; onbekende woorden blijven heel) en `vsa.syllabify.split_syllabic`. Vervangen `nl_hyphen.py` in bibliotheek. `eeuwen` is `eeu-wen`.
- **Fix:** in een terminal (TTY) voegden `validate`/`svg` bij `.vsa` en `.mvsa` stil Pyphen-gokken toe aan onbekende woorden (`onbekendwoord` werd `on-be-kend-woord`). De stille reparatie past nu alleen woorden uit de lettergreeplijst aan. Het commando `syllabify` (met TTY-vragen) is ongewijzigd.
- **Fix:** `vsa validate`/`vsa svg` herschreven stil een onbekend woord in scopes (`{/e_}ren` werd `{/eren_}`). Woorden die niet in de lettergreeplijst staan blijven nu ongewijzigd; validate meldt ze als onbekend met een voorstel.
- **Verwijderd (breaking):** `zoek=` in `:::include` en `@include-vsa`, en de opdracht
  `vsa resolve-catalogus`. Een include met `zoek=` geeft nu een foutmelding; gebruik
  `id=` / `id:` of een bestandspad. De site-zoekfunctie
  (`*.lyrics.txt`, zoektekst) is een andere keten en blijft ongewijzigd.
- **Gewijzigd (breaking, migratie stap 4 deel 2):** `id=` / `id:` wijst nu naar een map onder
  `content-source/catalogus/` (zangstuk/variant/uitvoeringsvorm) en moet precies één `.vsa`
  opleveren. `lokaal=` / `lokaal:` en `bron:` vervallen en geven een foutmelding.
  Het pakket `catalogus` uit `bron` is geen afhankelijkheid meer; de optie `--bron-root`
  van `markdown svg` en `markdown pdf` en de bron-checkout in CI zijn verwijderd.
- Docs/CLI-voorbeelden: overal `mvsa …` i.p.v. `vsa mvsa …` (bron = command);
  nested `vsa mvsa` verwijderd — alleen top-level `mvsa`
- CLI: score → `.mvsa` is `mxl mvsa` / `mscz mvsa` (conventie bron→doel); `import` verwijderd uit `mvsa`/`mxl`/`mscz`
- Canonieke maatnummers: MusicXML/MuseScore-`@number` blijft leidend;
  Coria-`[PAUZE]` krijgt `Np` zonder hernummering; import-`#maat N` gebruikt
  dat nummer (MSCZ-import zonder pauzematen in de schets)
- CLI: `mvsa musicxml` → `mvsa mxl`, `mvsa audio` → `mvsa mp3` (aliases
  `musicxml` / `audio` blijven werken); documentatie bijgewerkt
- `mvsa mxl` accepteert `.mscz` / `.mxl` (geen UTF-8-crash op binaire bronnen);
  validate/normalize/kuiser/mscz geven een duidelijke fout bij verkeerd type
- MVSA-import: A/T/B spiegelen op **duur** t.o.v. S (niet noot-index/lyrics),
  zodat lange noten + lyric-loze spacers (typisch MSCZ) Bb/T niet verschuiven
- MVSA-import: gerichte lyric-hacks — spaties in `end`-lyrics, `we-der-ke`,
  geen valse `dag-gaan`/`steun-van`/`Heer-richt`, `Ja_-cob` / `zon_-daars`
- MVSA L-normaalvorm: lone standaard-`~` weglaten; `~` blijft bij `&`-melisma
  en na recite-`)` (kuiser + import)
- MVSA-import: ASCII-waarschuwingsbanner na `# Imported:` (schets/checklist;
  entrypoints `mxl mvsa` / `mscz mvsa`)
- Testfixtures hersteld: `test-alleluia-toon-8.mvsa` en
  `test-kleine-intocht-zondag-hemelum.mvsa` (multi-`@sectie` voor roundtrips;
  ≠ catalogus-voorbeelden). `test-trisagion-…` blijft weg (geen testgebruik)
- MVSA→MusicXML: soft-wrap-`-` over systeemovergangen houdt de lopende toon
  (beginanker/`@start` reset); zelfde carry in eindanker-check en normalize

## 0.2.0 - MVSA-authoring, export en preview-audio

- MVSA: parser, validatie, normalize/align, **`mvsa kuiser`** (canonieke authoring-vorm)
- Export: MusicXML, MSCZ, PDF, preview-**audio** (`vsa audio` / `mvsa mp3` via MuseScore)
- Speelplan / layout voor partituur-navigatie
- Align bewaart leidende `|:` (repeat-start) op alle stokken
- Consumer-pin: tag `0.2.0` i.p.v. alleen `@main`

## 0.1.0 - eerste werkende ontwikkelversie

Bevat:

- parser;
- syntaxvalidatie;
- semantische validatie;
- SVG-rendering;
- Markdown/Hugo preprocessing;
- GitHub Actions CI;
- preview/productie build artifacts.

Nog niet stabiel:

- finale SVG-layout;
- MusicXML-export;
- meerstemmige VSA-uitbreiding.
