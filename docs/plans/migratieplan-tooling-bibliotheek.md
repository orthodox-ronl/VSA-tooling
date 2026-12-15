# Migratieplan: één implementatie per functie (tooling ↔ bibliotheek)

Status: **grotendeels uitgevoerd** (voorstel van 2026-11-16; stand 2026-12-15: stappen 1-10 klaar, zie "Stand" hieronder), niet normatief. Gebaseerd op een analyse van
`VSA-tooling` (`development`, commit `e6893bf`) en `bibliotheek` (`main`).

Bij tegenstrijdigheid gelden de [contract-index](../formats/contract-index.md),
[products-meta](../formats/products-meta.md) en de specificaties.
Verwant: [straat-clis.md](straat-clis.md) (producten per straat) en
[partituur-ir.md](partituur-ir.md) (Score-IR).

## Stand (2026-12-06)

| Stap | Stand                                                                                          |
| ---- | ---------------------------------------------------------------------------------------------- |
| 1-8  | Klaar (stap 8 opgegaan in "een straat, een fix" in bibliotheek).                               |
| 9    | Drie slices klaar; `mvsa_musicxml.py` van 3168 naar ca. 2330 regels.                           |
| 10   | `cli.py` van 4934 naar ca. 1150 regels; ruff schoon en in CI (beide repo's); `index_md_pdf.py` vier delen eruit. |

Nog open (geen haast):

- `musicxml_recite_expand.py` (XML-niveau) naast `mvsa_recite.py`: onderzocht (2026-12-06),
  **niet samenvoegen**. Het zijn twee kanten van één keten, geen dubbel werk: `mvsa_recite.py`
  maakt de partituurvorm 1-(n-2)-1 (stokloze breve-kop, `RECITE_PRINT_COLLAPSE_MIN = 6`);
  `musicxml_recite_expand.py` herkent die vorm in MusicXML na MuseScore (breve-kop, type
  long/breve/maxima, `stem none`) en maakt er voor het afspelen één kwart per lettergreep van.
  Gedeelde regels: alleen de herkenning van "feathered" (de eigenschappen `stemless` en
  `breve_head`), en die staan nergens dubbel in code, alleen als afspraak.
  Gedaan: de XML-hulpjes `local`, `child`, `children`, `text` staan in `musicxml_xml.py`.
  Onderzocht: `_syllables_from_lyric_text` in `musicxml_recite_expand.py` tegenover
  `syllabify.hyphenate_token_parts` (2583 unieke lyrictekst-aanroepen uit 360 `.mxl` en 224
  `.mvsa`-bronnen). Uitkomst: **syllabify kan dezelfde splitsing leveren**, met één aanpassing: eerst per
  woord de streepjes aan de rand weghalen (MuseScore-voortzetting `ge-`, `-ken`, `- lig`); zonder dat
  geeft `hyphenate_token_parts` `['-ken']`/`['-','lig,']` en telt een voortzetting ten onrechte als
  meerlettergrepig. Met die aanpassing: 0 verschillen. Daarnaast een **echt verschil in gedrag**: de
  oude functie roept `hyphenate_dutch_word(word)` aan zonder `allow_pyphen=False`; in een interactieve
  terminal (TTY) raadt Pyphen dan lettergrepen voor onbekende woorden (30 van de 2583 teksten, vooral
  Kerkslavische transliteratie: `svja` wordt `sv-ja`), in CI niet. De afspeelketen draait niet
  onder `force_noninteractive()`, dus lokaal en in CI kunnen de expansies uiteenlopen. De
  syllabify-variant (`allow_pyphen=False`, schrijver beslist) is overal deterministisch. Gedaan (#161):
  `_syllables_from_lyric_text` steunt op `hyphenate_token_parts` (met de rand-streepjes-stap);
  exports en 360 `.mxl`-bestanden byte-gelijk, alleen het TTY-gedrag is veranderd, bewust.
- `index_md_pdf.py` (bibliotheek, ca. 2680 regels): colofon en onderdelen staan in
  `pdf_onderdelen.py`, de bronzoekers in `pdf_bronnen.py` (catalogusmap als parameter; wrappers in
  `index_md_pdf.py` houden de testpatches op `CATALOGUS` werkend). Verder splitsen (compose-,
  build- en tekstbladfuncties) is optioneel en geen haast.
- Gedaan: `scripts/catalogus.py` is `scripts/catalogus_root.py` (bibliotheek #177).
- Gedaan in tooling: ruff-meldingen opgeruimd en `ruff check` in `scripts/check.cmd` (#155).
  Bibliotheek `scripts` is ook schoon, met `ruff check scripts` in `pages.yml` en `ruff.toml`
  (bibliotheek #178); zie [ruff-rapport.md](ruff-rapport.md).

## Aanleiding

Terugkerende bugs ("weer stale", fix in de ene exporter breekt de andere,
zelfde woord twee keer anders afgebroken) komen voort uit **dubbele
implementaties**, niet uit losse fouten. Vastgestelde situatie:

- **Meerdere wegen naar MusicXML in tooling:** `export_mvsa_to_musicxml`,
  `export_vsa_to_musicxml`, `export_score_ir_path_to_musicxml`,
  `export_mscz_to_playback_mxl` en `export_bron_to_mxl`. Score-IR wordt maar
  door 8 modules gebruikt, `mvsa_musicxml` door 17.
- **Product-orchestratie twee keer:** tooling (`street_products`,
  `street_product_export`) én bibliotheek (`sync_*_products`, met eigen
  `need_mxl`/`need_svg`-logica en 15 subprocess-aanroepen van `vsa.cli_*`).
- **Versheid twee keer:** `*.products-meta.json` (tooling) én in-file
  stempels (`scripts/product_meta.py`, 621 regels, plus `stamp_ok_or_meta`
  op 18 plekken).
- **Syllaben twee keer:** `syllabify` + woordenlijst in tooling, `nl_hyphen.py`
  met eigen `HYPHEN_EXCEPTIONS` in bibliotheek.
- **Afhankelijkheid van `bron` voor code:** tooling importeert het Python-pakket
  `catalogus` uit de repo `bron` (`catalogus_bridge`, `resolve_catalogus`,
  `include_vsa`, `markdown_include`). Het pakket `catalogus` is klein en zelfstandig
  (9 modules, circa 2.200 regels, alleen PyYAML als afhankelijkheid).
- **Naamconflict `catalogus`:** het pakket in `bron`, de eigen module
  `scripts/catalogus.py` in bibliotheek (catalogus-root en id's) en een niet
  verwant PyPI-pakket heten alle drie `catalogus`. Welke een `import catalogus`
  oplevert hangt af van pad en installatie. De losse map
  `C:\Git\orthodox-ronl\catalogus` is oud en ongebruikt en telt niet mee;
  de catalogus van stukken staat in bibliotheek.
- **Godsbestanden:** `cli.py` (4.470 regels), `mvsa_musicxml.py` (3.168),
  `index_md_pdf.py` in bibliotheek (2.989).

## Doelbeeld

- **VSA-tooling** is de enige plek voor "wat betekent dit bestand" en "hoe
  maak ik product X": parse, validate, syllaben/woordenlijst, Score-IR,
  export, products-meta, padcontract.
- **bibliotheek** beslist alleen "wat staat in de catalogus, wanneer, voor
  welke site": bladeren, handmatig/import overslaan, lifecycle, R2/Hugo, dunne
  CLI's die de tooling-API aanroepen.
- **`bron` levert geen code meer aan tooling.** Alle code die tooling uit
  `bron` haalt, komt in tooling zelf (stap 4); `bron` verdwijnt daarna als
  codeafhankelijkheid, en op termijn uit de keten.
- Eén functie = één implementatie. Dunne wrappers (zoals
  `bibliotheek/scripts/input_paths.py` en `street_meta.py`) zijn het patroon.

## Uitgangspunten

1. Niet alles in één run: **één branch en één PR per stap**.
2. **Vangnet vóór refactor:** geen kernexporter ontleden zonder golden- en
   contracttests (stap 5).
3. **Geen geschiedenis herschrijven** van `development`: de wip-commit is al
   gepusht. Herstel gaat via nieuwe commits met duidelijke berichten.
4. Elke stap heeft een meetbaar **klaar-als**; een stap waarvan het klaar-als
   niet gehaald is, is niet af.
5. Of Score-IR de enige hub wordt, is een **besluit** (stap 3), geen aanname.

## Werkafspraken (uit de Cursor-regels van VSA-tooling)

Elke stap wordt uitgevoerd volgens dezelfde regels die Cursor al gebruikt
(`AGENTS.md` en `.cursor/rules`):

- **Model:** `cost-control.mdc` staat standaard alleen Composer of Grok toe.
  Staat bij een stap Sonnet 5.5, Opus 5.5 of Fable 5.2, dan noem je dat model
  uitdrukkelijk in het bericht aan Cursor.
- **Één run, één mijlpaal:** bij een dure of onduidelijke opdracht stopt de
  agent, stelt een goedkoper pad voor en wacht op jouw OK.
- **Branch:** noem in elk bericht de branch (`branch-afstemming.mdc`). De agent
  wisselt niet stil van branch.
- **Commits en pushes:** alleen op uitdrukkelijk verzoek (`AGENTS.md`).
  Pull-request-commando's worden eerst voorgesteld.
- **Contracten eerst:** bij werk aan export, melisma, recite of producten opent
  de agent eerst `docs/formats/contract-index.md` en noemt het contract-id
  (`contracten-eerst.mdc`).
- **Documentatie in dezelfde ronde:** bij elke gedragswijziging werkt de agent
  man-pagina's, handleidingen en format-hubs mee bij
  (`docs-sync-with-code.mdc`).
- **Terminologie:** regels R1-R5 uit `bron/docs/specs/terminologie.md`.
- **Wijzigingen aan de VSA-specificatie** (ook het verhuizen van catalogus-specs
  in stap 4) beginnen met een Wijzigingsanalyse volgens `AI-INSTRUCTIONS.md`.
- **Commando's voor jou:** één plakbaar cmd-blok met `cd /d` en Windows-paden
  (`copy-pasteable-cli-commands.mdc`).

## Stappen

### 1. Baseline (tooling)

- Uitvoerder: Sonnet 5.5 (Cursor of Claude Code), in drie korte runs.
- 1a. Python 3.14-omgeving opzetten, volledige testsuite draaien, rode
  tests inventariseren en oorzaak per test vastleggen.
- 1b. Rode tests herstellen met kleine commits (code of test, per geval
  gemotiveerd); CHANGELOG bijwerken waar gedrag verandert.
- 1c. CI: `bron` pinnen op tag of commit in plaats van `ref: main` (tijdelijk,
  tot stap 4), en een Linux-testjob toevoegen naast Windows.
- Klaar als: `development` groen op CI (Windows en Linux) en een tag
  `baseline-2026-11` is gezet.

### 2. Inventaris (beide repos, alleen document)

- Uitvoerder: Sonnet 5.5 (leeswerk, geen code).
- Maak `docs/plans/migratiematrix.md`: taak → canonieke tooling-module →
  kopie in bibliotheek → besluit (verwijderen, wrapper of bewust
  bibliotheek-eigen), met bestandsnamen en regelaantallen.
- Klaar als: elke genoemde duplicaat uit "Aanleiding" een rij heeft en geen
  rij zonder besluit blijft.

### 3. Besluit en contract

- Uitvoerder: Opus 5.5 of Fable 5.2 (ontwerpafweging), met jou als beslisser.
- Leg in een korte ADR vast: canonieke exportketen
  (bron → normalize → Score-IR → afgeleiden, of een bewust andere keten),
  welke functies de publieke API vormen, en hoe bibliotheek de tooling-versie
  pint (er bestaat al `vsa-tooling.pin` met `bump-vsa-tooling-pin.cmd`; dat
  bestaande mechanisme wordt vastgelegd, er komt geen nieuw ontwerp). Beslis ook de naam en
  plek van de catalogus-code in tooling (stap 4) en waar de data
  (`zangstukken/`, `alias-blokken.yaml`) blijft.
- Voorstel: [adr-001-exportketen-en-catalogus.md](adr-001-exportketen-en-catalogus.md),
  met per vraag opties, een aanbeveling en een kolom voor het besluit.
- Klaar als: ADR gemerged en in de contract-index gelinkt.

### 4. Catalogus-code naar tooling (`bron` eruit)

- Uitvoerder: Sonnet 5.5; naam en API-grens volgen uit het ADR van stap 3.
- Het pakket `catalogus` uit `bron` (`alias_index`, `alias_blokken`,
  `alias_sync`, `zoek`, `include_ref`, `normalize`, `errors`, `cli`) verhuist
  mee met zijn tests (`test_alias_*`, `test_catalogus_zoek`) en fixtures naar
  tooling, als subpakket (voorstel `vsa.catalogus`, niet als top-level
  `catalogus`, vanwege het naamconflict).
- Tooling gaat over op de eigen code: `catalogus_bridge`, `resolve_catalogus`,
  `include_vsa`, `markdown_include` en `tests/test_catalogus_package_guard.py`.
  De dependency `catalogus>=0.1.0`, de bootstrap-stap en de CI-checkout van
  `bron` voor code vervallen.
- Het zoeken naar een `bron`-map met `zangstukken/` (nu hard in `cli.py`,
  `catalogus_bridge.py`, `markdown_include.py`) wordt een instelbare
  data-root (bijvoorbeeld in `vsa.toml`), zodat tooling niet meer aan een
  map met de naam `bron` vastzit.
- De inventaris van stap 2 moet laten zien welke consumenten in bibliotheek
  en `bron` het pakket gebruiken (19 bibliotheek-scripts importeren een module
  `catalogus`; een deel daarvan is de eigen `scripts/catalogus.py`).
  Hernoem `scripts/catalogus.py` in bibliotheek (bijvoorbeeld naar
  `catalogus_root.py`), zodat de naam `catalogus` vrijkomt.
- Klaar als: `pip install vsa-tool` werkt zonder `bron`, tooling heeft geen
  `import catalogus` meer, de meeverhuisde tests zijn groen in tooling, en de
  CI checkt `bron` niet meer uit voor code.

### 5. Vangnet

- Uitvoerder: Sonnet 5.5.
- Lees eerst de [contract-index](../formats/contract-index.md) en de
  [checklists](../formats/canonical-checklists.md). Schrijf daarna golden- en
  contracttests voor MXL, SVG en MSCZ in tooling. Elke test noemt het
  contract-id in zijn naam of docstring.
- Dekken in elk geval: same-pitch melisma (M5a voor MXL; S13 en R7 voor MSCZ),
  melisma-lyrics (K2, K3), recite-playback zonder print-collapse (M10) en de
  partituurlayout (S2, S4).
- Klaar als: elk bekend regressiegeval, bijvoorbeeld same-pitch melisma, in
  precies één pytest in tooling faalt en die test zijn contract-id noemt.
- Status (2026-11-24): uitgevoerd in `tests/test_contract_vangnet.py` (M5a, K2,
  K3, M10, S2, S4, S13/R7). Gecontroleerd door de code tijdelijk te breken: de
  S13-collapse breken laat alleen de S13-test falen, de M5a-collapse breken alleen
  de M5a-tests. **Niet gedekt:** SVG-golden (er is geen contract-id voor
  SVG-uitvoer in de checklists gevonden) en MSCZ via MuseScore zelf (MuseScore is
  hier niet geïnstalleerd; de MSCZ-postprocess is getest op synthetische XML).

### 6. Versheid

- Uitvoerder: Sonnet 5.5.
- Bibliotheek controleert en synct alleen nog op products-meta
  (`vsa.products_meta.freshness`). Eenmalig migratiescript voor bestaande
  stempels; stamp-fallback weg.
- Klaar als: `stamp_ok_or_meta` nergens meer voorkomt en
  `scripts/product_meta.py` weg is of alleen nog een dunne wrapper.
- **Afstemming met de "straten"-lijn in bibliotheek (2026-11-28):** de
  bibliotheek bouwt één graaf (`scripts/plan.py`) die per bronsoort weet welke
  producten eruit komen; `fix` loopt die graaf af, zodat één run genoeg is.
  Deze stap levert daarvoor de **ene versheidsfunctie** in tooling
  (`vsa.products_meta.freshness`), inclusief verborgen invoer (woordenlijst,
  template, recept-versie). De graaf in bibliotheek roept die functie aan;
  tooling bouwt zelf geen graaf. Wijzigingen in `product_meta.py`,
  `check_*` en `sync_*` in bibliotheek gaan via de straten-chat (zie
  `WERKVERDELING.md`).

#### Ontwerp versheid (2026-11-28; tooling-deel gebouwd)

**Stand:** de tooling-kant staat in `vsa.products_invoer` en
`vsa.products_meta` (schema 3, `freshness(..., invoer="los"|"streng")`,
`upgrade_meta`). Afwijkingen van dit ontwerp: de standaardstand `los` kijkt
alleen naar de bron-hash, omdat de woorden-vergelijking de actieve woordenlijst
nodig heeft (anders lijkt elk product verouderd); `streng` doet de hele
vingerafdruk. Het template telt alleen voor een `.vsa`. De omzetting van schema 2
is een functie (`upgrade_meta`), nog geen CLI-commando. Wat nog moet: de
bibliotheek schakelt de sporen om naar deze ene functie en naar `streng`
(straten-chat), en vult de PDF-sidecar aan.

Eén vingerafdruk per product, berekend door `vsa.products_meta`:

1. **Samenstelling.** `invoer_sha256` = hash over: de bytes van de bron
   (zoals ze ná `validate` op schijf staan), de woorden-component, de
   template-component en de recept-versie. Elke component staat ook apart in de
   meta onder `invoer`, zodat `freshness` kan zeggen *wat* veranderde.
2. **Woorden.** De woordkernen uit de bron (bestaande
   `iter_vsa_lyric_word_cores` en `iter_mvsa_lyric_word_cores`) met per woord
   de vorm uit de woordenlijst (of "onbekend"); hash over de gesorteerde
   paren. Een wijziging in de woordenlijst maakt dus alleen producten
   verouderd die dat woord gebruiken.
3. **Template.** De hash van het template dat de bron in zijn frontmatter noemt
   (`template_library`); zonder template een lege component.
4. **Recept-versie.** Een getal per productsoort (`RECEPT_VERSIE` in
   `vsa.products_meta`), met de hand opgehoogd in dezelfde PR als een bewuste
   wijziging van de export-uitkomst. De tooling-commit telt **niet** mee.
5. **Schema 3.** `products-meta` krijgt `invoer`; `bron_sha256` blijft staan.
   `freshness` geeft `stale` met reden, bijvoorbeeld "woordenlijst: 'melodie'
   veranderd" of "recept mvsa 3 -> 4".
6. **Overgang.** Schema 2 blijft leesbaar: standaard (`invoer="los"`) geldt de
   bestaande bron-hash-controle, met de reden "oud schema". `invoer="streng"`
   eist schema 3. Een eenmalig commando schrijft de `invoer` voor producten
   die nu `ok` zijn en laat verouderde staan. De bibliotheek schakelt naar
   `streng` zodra de straten-graaf klaar is.
7. **PDF's.** Besluit (2026-11-30, migratie-chat): voorlopig geen sidecar voor
   `index.md.pdf`. Redenen: PDF's worden alleen lokaal en in CI gebouwd en staan
   niet in git; CI bouwt ze altijd vers; lokaal klopt de bestandstijd zolang
   niemand de afhankelijkheden buiten `fix` om wijzigt. Er is dus geen
   waargenomen fout om op te lossen, en het bouwen gebeurt op vele plekken in
   `index_md_pdf.py` (voorzien, tekstblad, blad, translit, varianten,
   watermerk) zodat een inhoud-hash daar veel regels raakt zonder dat ik het
   zonder Chromium kan proberen. Heropenen als `check` na een `git pull` of op
   een tweede computer ten onrechte `stale-pdf` meldt. `plan.py --vergelijk`
   laat zien of plan en check bij de PDF's uit elkaar lopen.
8. **Open vragen.** (a) Welke producten hangen werkelijk van het template af?
   (b) Wie hoogt de recept-versie op: voorstel is de PR die de export wijzigt,
   met een regel in `CHANGELOG.md`.

#### MuseScore in CI (besluit 2026-11-30, migratie-chat)

- **Besluit:** de workflow "Producten in CI" (bibliotheek) is de enige
  producent van alle producten die MuseScore nodig hebben (svg's en de
  mxl van `.mscz`). Eenmalig is de hele catalogus opnieuw gemaakt
  (bibliotheek PR #120, Linux-MuseScore 4.7.x).
- **Lettertype:** de partituren gebruiken Source Sans 3; de CI installeert
  dat (bibliotheek PR #124), anders kiest MuseScore op Linux een ander
  lettertype en komen lyrics te dicht opeen. Gecontroleerd op een proefstuk.
- **Nog te doen (na het hernoemen van de translit-bestanden):** lokaal
  `fix` slaat MuseScore-stappen over (CI maakt ze) en `check` meldt ze niet
  als lokale fout; criterium "tweede `fix`-run schoon" blijft gelden.
  Een PR van de CI start de vereiste check niet vanzelf (GITHUB_TOKEN);
  daar komt een oplossing voor.
- **Open:** lyricsafstand blijft in MuseScore-uitvoer soms krap
  (bijv. maat 2-3 van onder-uwe-hoede); apart bekijken.

### 7. Syllaben

- Uitvoerder: Sonnet 5.5.
- Voeg `HYPHEN_EXCEPTIONS` samen in `data/syllable_dictionary.nl.txt`
  (waar `vsa.toml` al naar verwijst). Test dat tooling-syllabify voor elke
  uitzondering dezelfde splitsing geeft; `nl_hyphen.py` wordt wrapper en
  daarna verwijderd.
- Besluiten (2026-11-20, door de eigenaar): `eeuwen` wordt `eeu-wen`, conform
  het woordenboek in bibliotheek; de uitzondering `eeuw-en` in `nl_hyphen.py`
  vervalt. `koninkrijk` blijft `ko-nink-rijk`. Het woordenboek wijzigt verder
  niet, behalve dat de overige uitzonderingen die er nog niet in staan worden
  toegevoegd (12 woorden, zie de migratiematrix).
- Klaar als: `nl_hyphen.py` weg is en geen consument meer eigen
  uitzonderingen bijhoudt.

### 8. Product-sync dun maken

- Uitvoerder: Sonnet 5.5, één script per run.
- Volgorde: `sync_mvsa_products`, `sync_vsa_products`, `sync_mscz_products`,
  `sync_audio_products`, `sync_lyrics_products`, `sync_tekstblad_products`.
  Elk delegeert aan de tooling-API; bibliotheek houdt alleen filter en beleid.
- Klaar als: geen `need_mxl`/`need_svg`-logica meer in bibliotheek en per
  script één smoke-test die bewijst dat de tooling-API wordt aangeroepen.
- **Aangepast (2026-11-28):** deze stap gaat op in "Eén straat, één fix"
  (Taak 3 van de straten-chat in bibliotheek, `plan.py` en `fix.py`). Elk
  `sync_*`- en `check_*`-script wordt daar een dunne aanroep van dezelfde
  graaf-onderdelen. Tooling levert alleen de API per product ("maak product X
  uit bron Y"); het omschrijven van de scripts zelf valt onder die taak. Het
  klaar-als hierboven blijft gelden en wordt daar gemeten.

### 9. Export-kern ontleden (tooling)

- Uitvoerder: Opus 5.5 of Fable 5.2.
- `mvsa_musicxml.py` opsplitsen per slice, in lijn met het ADR uit stap 3;
  melisma, recite en layout in één codepad via de contract-hub. Na elke
  slice moeten de tests uit stap 5 groen zijn. Volgens
  `mvsa-export-contracten.mdc` wordt een nieuwe of gewijzigde regel (M5a, M10,
  S13 en verwante regels) in dezelfde pull request in `canonical-checklists.md`
  bijgewerkt.
- Klaar als: geen exporter meer een eigen kopie van melisma/recite-logica
  heeft en `mvsa_musicxml.py` aanmerkelijk kleiner is.
- **Voortgang:** slice 1 (2026-12-02) = cue-tekst-helpers (`cue_text_for_score`,
  `wrap_tekst_at_ellipsis`, `estimate_cue_width_tenths`, `osmd_width_factor_for_cues` (inmiddels vervallen),
  `_prepare_partituur_tekst_frames`) naar `src/vsa/mvsa_cue_tekst.py`; `mvsa_musicxml.py`
  importeert de namen opnieuw. Gedrag en regels ongewijzigd (geen checklist-wijziging).
  Slice 2 (2026-12-02) = navigatiemarkeringen (`_emit_nav_marks` e.a.) naar
  `src/vsa/mvsa_nav_marks.py` en maatstreep-codes/-uitvoer (`_mvsa_bar_to_style`,
  `_emit_measure_barlines` e.a.) naar `src/vsa/mvsa_barlines.py`; zelfde werkwijze.
  Slice 3 (2026-12-05) = melisma naar `src/vsa/mvsa_melisma.py`, recite-printmodel naar
  `src/vsa/mvsa_recite.py`, en `NoteEvent`/`LyricSyllable`/`_carry_marks` naar
  `src/vsa/mvsa_note_events.py`; zuivere verplaatsing, namen blijven importeerbaar.
  Open: `musicxml_recite_expand.py` (XML-niveau) samenvoegen of niet is een ontwerpvraag.
- **Eerst afstemmen:** de werkplannen `eigen-partituur-svg.md` en
  `partituur-ir.md` (open PR's #76 en #77) raken dezelfde export- en
  Score-IR-keten. Begin pas aan een slice als duidelijk is welke bestanden
  daar nog worden gewijzigd; meld de slice eerst in `WERKVERDELING.md`.

#### Voorbereiding slice 3 (melisma en recite, 2026-12-03)

- Melisma-blok in `mvsa_musicxml.py`: `_pitch_equal` t/m `_apply_melisma_slurs_by_syllable`
  (ca. 380 regels: `_note_divs`, `_duration_from_divs`, `_pack_safe_divs`,
  `_pack_same_pitch_run`, `_finalize_same_pitch_run`, `_collapse_same_pitch_melisma`,
  `_apply_melisma_slurs_by_syllable`). Doel: `src/vsa/mvsa_melisma.py`.
- Recite-blok: `_collapse_recite_for_partituur` t/m `_apply_recite_print_collapse_to_measure`
  (ca. 170 regels). Doel: `src/vsa/mvsa_recite.py`.
- `score_ir.py` importeert `_collapse_same_pitch_melisma` uit `mvsa_musicxml`; die naam
  blijft daar importeerbaar. `musicxml_recite_expand.py` (XML-niveau, port uit VSA-demo,
  voor `mscz score-ir --musicxml`) is een andere laag; samenvoegen met de recite-logica hoort bij het
  "klaar als"-criterium en is een ontwerpvraag voor na de verplaatsing, niet erbij.
- Volgorde: Cursor wijzigt in `feat/eigen-partituur-svg` (PR #136) alleen
  `_finalize_same_pitch_run` (L3/K4: `begin` niet naar `single`). Dus eerst #136 naar
  development, dan pas verplaatsen (anders conflict op een functie die ik verplaats).
  Tests: `test_contract_vangnet`, `test_musicxml_regression`, `test_mvsa_musicxml`,
  `test_musicxml_reciting`; en byte-vergelijking van de export van alle voorbeeld-`.mvsa`.

#### Voorbereiding stap 10: `cli.py` opdelen (2026-12-03)

`cli.py` heeft 4774 regels, 66 functies. Groot: `_build_mvsa_parser` (879), `_build_parser` (518),
`main` (ca. 950 met `_run`), `_cmd_mvsa_syllabify` (166), `_cmd_syllabify` (138),
`_cmd_mvsa_svg`/`_cmd_mvsa_pdf` (Cursor). Plan in kleine PR's, patroon `kuiser_cli.py`
(module met `run`/argumentfuncties; `cli.py` importeert de namen opnieuw, tests blijven werken):

1. C0: gedeelde helpers (`_cli_collect_sources`, `_cli_resolve_existing`, `_collect_paths_unique`,
   `_reject_*`, `_cli_reject_multi_single_opts`; ca. 130 regels) naar `cli_gedeeld.py`
   (voorkomt kringverwijzingen).
2. C1: syllabify (`_cmd_syllabify`, `_cmd_mvsa_syllabify`, beide dictionary-gates, status/summary;
   ca. 485 regels) naar `cli_syllabify.py`.
3. C2: audio (`_cmd_audio`, `_cmd_mvsa_audio`, `_add_*_audio_format_parsers`; ca. 300 regels).
4. C3: `_cmd_vsa_format`, `_cmd_vsa_kuiser`, `template`/`template-validate`, `taal`, `zoektekst`.
5. C4: mvsa-omzettingen (`normalize`, `transpose`, `kuiser`, `score-ir`, `musicxml`, `mscz`, `vsa`, `text`).
6. Laatst, na Cursors PR #136: `_cmd_mvsa_svg`, `_cmd_mvsa_pdf` (`--engine eigen`,
   `_cmd_mvsa_svg_eigen`) en de parserbouw (`_build_mvsa_parser`/`_build_parser` per
   subcommando als `add_<naam>_parser`). Tot dan raak ik die regels niet.

**Voortgang (2026-12-06):** C0-C4 gedaan: `cli_gedeeld.py`, `cli_syllabify.py`, `cli_audio.py`,
`cli_bron.py`, `cli_mvsa_omzet.py` en (extra) `cli_opties.py` voor de translit- en
partituurstijl-opties. `cli.py` ging van 4934 naar ca. 2880 regels.
Punt 6 (deels): `cli_mvsa_druk.py` (mvsa pdf/svg), `cli_parser_mvsa.py` en
`cli_parser_vsa.py`; `cli.py` ca. 1150 regels. Open (niet nodig): de twee
parserfuncties verder splitsen in `add_<naam>_parser` per subcommando.

Elke PR: `tests/test_cli_input_contract_scan.py` (G2: geen ad-hoc `rglob`), alle tests,
en een vergelijking van `vsa -h` en `vsa <commando> -h` voor en na.

### 10. Opruimen

- Uitvoerder: Sonnet 5.5 (Haiku 5.5 voor de mechanische klussen).
- `cli.py` opsplitsen (één module per subcommando, patroon `kuiser_cli.py`),
  `index_md_pdf.py` uitdunnen, ruff toevoegen, rommel in de root opruimen
  (`_fix_tests2.py`, `README-step*.md`, `.tmp-bron-specs/`).
- Klaar als: de lijst in "Aanleiding" geen open punten meer heeft.

## Succesmaat

Een regressie (bijvoorbeeld same-pitch melisma) faalt in **één** pytest in
tooling. Bibliotheek heeft voor die regressie geen parallelle assert meer,
alleen een smoke-test die bewijst dat de tooling-API is aangeroepen.

## Open punten

- Score-IR als enige hub (stap 3).
- Subprocess versus in-process: het probleem is dubbel beleid, niet het
  subprocess zelf. In-process vraagt een stabiele API en een gepinde versie.
- Data versus code: `zangstukken/` en `alias-blokken.yaml` zijn inhoud, geen
  code. Moeten `zangstukken/` en `alias-blokken.yaml` in `bron` blijven, naar
  bibliotheek of naar tooling? Het antwoord bepaalt of `bron` echt "eruit" kan
  of alleen als codeafhankelijkheid.
- Normatieve catalogus-specs (`bron/docs/specs/catalogus-*.md`) en de
  `catalogus`-CLI-handleidingen horen bij de code; per document beslissen of
  ze mee verhuizen of vanuit tooling naar `bron` blijven linken.
- Cross-repo wijzigingen raken twee repos: per stap afspreken welke PR eerst
  mergt.
