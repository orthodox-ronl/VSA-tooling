# mvsa ↔ MusicXML/MSCZ — conversies en canonieke vormen

| Veld            | Waarde                                                                                                                                          |
| --------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| **Status**      | werkplan                                                                                                                                        |
| **Doel**        | Betrouwbare conversies tussen `.mvsa`, `.mxl`/`.musicxml` en `.mscz`, plus normalisatie (diagonaal)                                             |
| **Draft-spec**  | [`docs/specification-mvsa/`](../specification-mvsa/README.md)                                                                                   |
| **Gerelateerd** | [mvsa-v0-syntax](mvsa-v0-syntax.md), [MusicXML-export](../guides/musicxml-export.md), [vsa-templates](../specification-vsa-templates/README.md) |

Dit is het **werkplan** voor conversietooling. Normatieve mvsa-schrijfregels
blijven in `specification-mvsa/`. Dit document legt vast: welke conversies we
willen, welke CLI-vorm, canonieke defaults, en in welke volgorde we bouwen.

---

## 1. Conversiematrix

Rijen = **bron**, kolommen = **doel**. De **diagonaal** is normalisatie: een
bestand waarin iets is gewijzigd of gemengd geschreven weer naar een gekozen
canonieke vorm brengen (zelfde formaat).

| Bron ↓ \ Doel →          | `.vsa`                                      | `.mvsa`                                               | `.mxl` / `.musicxml`                                                                                   | `.mscz`                                                                                                        | `.mp3` / audio         | `.midi` / `.mid`   |
| ------------------------ | ------------------------------------------- | ----------------------------------------------------- | ------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------- | ---------------------- | ------------------ |
| **`.vsa`**               | validate (geen `vsa normalize`)             | — (niet v0)                                           | `vsa score-ir --musicxml`                                                                                              | via MXL / templates                                                                                            | `vsa audio`            | — (niet gepland)   |
| **`.mvsa`**              | **`mvsa vsa`** (E1–E6; product `.mvsa.vsa`) | **`mvsa normalize`** / **`kuiser`** / **`transpose`** | `mvsa score-ir --musicxml` · `score-ir` · `mvsa svg`                                                                   | **`mvsa mscz`**                                                                                                | `mvsa mp3`             | — (niet gepland)   |
| **`.mxl` / `.musicxml`** | —                                           | **`mxl mvsa`**                                        | — (vervallen) | `mxl mscz`                                                                                                     | `vsa audio`            | — (niet gepland)   |
| **`.mscz`**              | —                                           | **`mscz mvsa`** (via mxl)                             | `mscz score-ir --musicxml`                                                                                             | **`mscz normalize`** → [checklist MSCZ](../formats/canonical-checklists.md#checklist-mscz-partituur-musescore) | `vsa audio` (fallback) | — (niet gepland)   |
| **`.midi` / `.mid`**     | —                                           | —                                                     | —                                                                                                      | —                                                                                                              | —                      | — (niet gepland)   |

**Audio (``.mp3``):** preview-luisteren via MuseScore — zie
[formats/audio.md](../formats/audio.md). **``.midi``:** **niet gepland**
(preview = audio) — zie [formats/midi.md](../formats/midi.md).

Hub: [Formaten & CLI](../formats/index.md).

Legenda status in dit traject:

| Cel           | Betekenis                          |
| ------------- | ---------------------------------- |
| **bestaat**   | Werkende CLI / script in deze repo |
| **nieuw**     | Te bouwen in dit plan              |
| **diagonaal** | Zelfde formaat → canonieke vorm    |
| **—**         | Bewust niet in v0 van dit plan     |

**Diagonaal (expliciet):**

- **`.mvsa` → `.mvsa`:** default **behoud noteernamen** (`preserve`); optioneel
  herschrijven naar `doremi` / `a-g` (alias `abc`) / `vsa` / `ag-vsa`; octaafstijl
  (`@oct` vs. later marker); kolom- + maatstreep-uitlijning inclusief `&` in
  melisma (kuiser / `align_mvsa_columns`; spaties rond `&` neutraal).
  **Tonica verzetten:** `mvsa transpose --to …`
  (andere `@do`; `@mode` blijft; default `--pitch ag-vsa`).
- **`.vsa` → `.vsa`:** alleen waar tooling al een canonieke schrijfvorm afdwingt
  of gaat afdwingen; geen scope-creep hier.
- **`.mxl` → `.mxl` / `.mscz` → `.mscz`:** normaliseer naar de
  [canonieke checklists](../formats/canonical-checklists.md) (Coria vs
  partituur), niet herdefiniëren van MusicXML/MuseScore.
- **Audio (``.mp3``):** preview-luisteren; zie [formats/audio.md](../formats/audio.md).
- **`.midi`:** niet gepland (preview = audio).

---

## 2. Canonieke vormen (index)

Wat **wij** vastleggen vs. externe standaarden:

| Formaat              | Wat canoniek is (van ons)                                             | Waar vastgelegd                                                                                                                              |
| -------------------- | --------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| `.vsa`               | Eenstemmige VSA 1.0-schrijfvorm                                       | [`specification/`](../specification/README.md), bron-glossary                                                                                |
| `.mvsa`              | LSATB, sync, recite, kolommen, directives; pitch-varianten equivalent | [`specification-mvsa/`](../specification-mvsa/README.md)                                                                                     |
| `.mxl` / `.musicxml` | Checklist Coria/`playback`: vier parts S/A/T/B                        | [canonieke checklists](../formats/canonical-checklists.md), [rendering](../specification/rendering.md#musicxml-export)                       |
| `.mscz`              | Checklist partituur: twee balken SA/TB, geen stem-labels              | [canonieke checklists](../formats/canonical-checklists.md), [vsa-templates / pitfalls](../specification-vsa-templates/rendering-pitfalls.md) |
| `.mp3` / audio       | Preview-luisteren; MuseScore-defaults                                 | [formats/audio.md](../formats/audio.md)                                                                                                      |
| `.midi` / `.mid`     | Niet gepland (preview = audio)                                        | [formats/midi.md](../formats/midi.md)                                                                                                        |

### Pitch op stemregels (mvsa; keuze bij export/normalisatie)

| Id         | Betekenis                                                                                                      |
| ---------- | -------------------------------------------------------------------------------------------------------------- |
| `preserve` | **Default** bij `.mvsa` → `.mvsa`: laat bronspelling staan                                                     |
| `ag-vsa`   | **Import-default.** Per systeem: eerste noot a–g, daarna EHM; a–g-eindanker (octaaf via `--octave-style`)      |
| `doremi`   | Laddergraden `do` `re` `mi` … (+ octaafsuffix / `#`/`b`); niet met `--octave-style none`                       |
| `a-g`      | Toonnamen `a`–`g` / `bb` / `f#` (octaaf via `--octave-style`); CLI-alias: `abc`                                |
| `vsa`      | Eerste toon doremi, daarna EHM; bij import ook a–g-eindankers                                                  |

L-regel (lyrics, ELM, recite, melisma) blijft semantisch gelijk. Alleen bij
expliciete herschrijf-`pitch` verandert de hoogte-spelling op S/A/T/B.

### Octaafstijl (mvsa)

| Stijl                             | Betekenis                                                                 | Rol in gegenereerde output                                      |
| --------------------------------- | ------------------------------------------------------------------------- | --------------------------------------------------------------- |
| `@oct`                            | Relatieve a–g t.o.v. schrijf-do (`Bb`, `c+`); `@oct T=-1 B=-1`            | **Default, canoniek**                                           |
| `none`                            | Wetenschappelijk absoluut (`Bb4`, `c5`); geen bruikbare `@oct` bij import | Alleen a–g / ag-vsa / vsa-eindankers; **niet** met `doremi`     |
| Marker (voorstel `T-1:` / `S+1:`) | Zelfde *bedoeling* als schrijfoctaaf — **niet** `@start`                  | Nog niet geïmplementeerd                                        |

**Besluit (plan):** `T-1:` (als we die marker later toestaan) = equivalent aan
`@oct T=-1` (schrijfoctaaf), niet startanker. Huidige marker-grammatica
`[LSATB] digit* ":"` gebruikt cijfers voor **stemnummer** (`T1:`); signed
octaaf in de marker is een bewuste syntax-uitbreiding later, niet stilzwijgend
hergebruik van `digit*`.

### Bestandsnaamgeving (conventie)

- Default CLI-output (zonder `-o`): `stem.brontype.doeltype`, bv.
  `naam.mvsa.mxl`, `naam.mscz.mxl`, `naam.mvsa.mp3`.
- Expliciet `-o` mag een korte naam blijven (`-o out.mxl`).
- Tools kijken naar de **laatste** extensie.
- Normatieve korte tekst + checklist-context:
  [canonieke checklists — naamgeving](../formats/canonical-checklists.md#bestandsnaamgeving-conventie).

---

## 3. Doel-CLI (bron = command)

Elke conversie-entry leest één brontype:

| Command             | Bron                                  | Acties (richting)                                                                              |
| ------------------- | ------------------------------------- | ---------------------------------------------------------------------------------------------- |
| `vsa`               | `.vsa`                                | validate, musicxml, svg, …; later `normalize` waar zinvol                                      |
| `mvsa`              | `.mvsa`                               | validate, mxl, mscz, pdf, mp3, ogg, wav, normalize, transpose, kuiser                          |
| `mxl`               | `.mxl` / `.musicxml`                  | mvsa; mscz; **validate** / **normalize** (playback-checklist)                                  |
| `mscz`              | `.mscz`                               | mvsa; mxl (MuseScore); **text** (lyrics via temp-mxl); **compare** (t.o.v. verse import)       |
| `vsa text`          | `.vsa` / `.mvsa` / MusicXML / `.mscz` | platte tekst (referentie voor [`zoektekst`](../formats/zoektekst.md); optioneel `.lyrics.txt`) |
| `vsa audio`         | `.mxl` / `.vsa` / …                   | preview ``.mp3`` via MuseScore                                                                 |

**Commando:** top-level `mvsa` (bron `.mvsa`).
Windows: `scripts\mvsa.cmd`, `scripts\mxl.cmd`, `scripts\mscz.cmd`.

---

## 4. Trade-offs (kort)

| Onderwerp        | Keuze in dit plan                                                                                                                                                                                                                                                |
| ---------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| MSCZ uit mvsa    | **Keten** `mvsa → partituur-mxl (SA/TB) → mscz` + strip labels — checklist-conform                                                                                                                                                                               |
| MXL ↔ MSCZ CLI   | `mxl mscz` → partituur; `mscz score-ir --musicxml` → vier parts                                                                                                                                                                                                            |
| Octaaf in output | Altijd `@oct` in gegenereerde canonieke mvsa                                                                                                                                                                                                                     |
| Import           | **Werkbank-bewerkvorm** (niet catalogus-klaar): lossy; woordstreepjes/lyrics nakijken; succes = pitch/duur/lyrics-equivalentie. `.mxl` → SATB P1–P4; `.mscz` → MuseScore → SATB-explode; soft-wrap; holds; recite; default `ag-vsa` → ankers + eindankers        |
| Scope            | Geen `@voices` / blokhergebruik tenzij export het eist                                                                                                                                                                                                           |

---

## 5. Slices (volgorde)

### Stap 1 — Matrix + index + doorverwijzingen ✅

**Criterium:** dit plan staat in MkDocs; `specification-mvsa` en `open-points`
verwijzen ernaar; diagonaal is expliciet in de matrix.

### Stap 2 — `normalize` (diagonaal `.mvsa` → `.mvsa`) ✅

```text
mvsa normalize PATH [-o OUT] [--pitch {preserve,doremi,a-g,vsa,ag-vsa}]
                   [--octave-style {@oct,none,marker}]
```

- **Default `--pitch preserve`:** noteernamen op S/A/T/B blijven zoals in de
  `.mvsa`-bron; alleen canonieke kolomuitlijning. Expliciet `doremi` / `a-g` /
  `vsa` / `ag-vsa` herschrijft hoogten.
- Import uit `.mxl`/`.mscz` gebruikt **`ag-vsa`** als default (geen bronnotatie
  om te bewaren).
- **`--octave-style` (a–g / ag-vsa):**
  - **`@oct` (default, canoniek):** relatieve toonnamen t.o.v. schrijf-do
    (`Bb`, `c+`, `c-`); past bij `@oct`-directives. Wetenschappelijk cijfer
    (`Bb4`) hoort **niet** bij deze stijl.
  - **`none`:** wetenschappelijk absoluut (`Bb4`, `c5`); `@oct` wordt bij
    import weggelaten. **Niet** toegestaan met `--pitch doremi`.
  - **`marker`:** nog niet geïmplementeerd → foutmelding.
- EHM-cijfervormen `/3` / `\2` worden bij resolve ondersteund.

**Criterium (gehaald):** `preserve` houdt bladcijfer/do-re-mi/mix intact;
`schets2-oct-doremi`: `normalize --pitch a-g` → validate OK → MusicXML-pitches
identiek; ook `doremi → abc → doremi`, `--pitch vsa` en `--pitch ag-vsa`
pitch-equivalent (`tests/test_mvsa_normalize.py`).

### Stap 2b — `transpose` (andere tonica, zelfde modus) ✅

```text
mvsa transpose PATH --to TONIC [-o OUT] [--pitch {doremi,a-g,vsa,ag-vsa}]
```

- Verschuift alle `@do`-regels en klinkende stemtonen naar `--to` (vorm als
  `@do`: `F4` of `F` zonder octaafcijfer).
- `@mode` blijft gelijk (majeur → majeur).
- Default `--pitch ag-vsa`; default-uitvoer sibling `<stem>.transposed.mvsa`.
- Man-pagina: [`mvsa transpose`](../reference/cli/mvsa.md#mvsa-transpose).

**Criterium (gehaald):** `alleluia-9b-toon-3-vokn.mvsa` (Eb → F): validate OK;
MusicXML-MIDI overal +2 (`tests/test_mvsa_transpose.py`).

### Stap 3 — MSCZ-export uit mvsa ✅

Keten: `.mvsa` → **partituur**-`.mxl` (SA/TB, lege part-namen) → MuseScore CLI
→ `.mscz` → stem-indicaties uit.

```text
mvsa mscz PATH [-o OUT] [--section ID] [--musescore PATH] [--keep-mxl PATH]
```

- Module: `vsa.mvsa_mscz` + `vsa.mscz_partituur` + `vsa.musescore_cli`.
- MuseScore-CLI via `musescore_cli`: **één conversie tegelijk** (lockbestand
  in de temp-map), zodat Windows geen Access Denied geeft wanneer twee
  exports elkaars `.mscz`/SVG’s vasthouden.
- Playback/Coria blijft `mvsa score-ir --musicxml` (vier parts).

**Criterium (gehaald):** met MuseScore 4 lokaal: twee Parts, geen Soprano-labels
(`tests/test_mvsa_mscz.py`; skip als MuseScore ontbreekt).

### Stap 4 — Import (score → mvsa) ✅

```text
mxl mvsa PATH [-o OUT] …
mscz mvsa PATH [-o OUT] …
```

- Bron: `.mxl` / `.musicxml` direct (SATB P1–P4); `.mscz` via MuseScore →
  temp-`.mxl` → **SATB-explode** (zelfde als `mscz score-ir --musicxml`) → parser.
- Soft-wrap ~80 tekens per LSATB-systeem; één te lange maat blijft één systeem.
- Same-pitch holds (ook over maat- en **systeem**grenzen) → `-` op stemregels;
  export/validatie dragen de lopende toon over (beginanker reset) — zie
  [semantics — systeemovergangen](../specification-mvsa/semantics.md#lopende-toon-over-systeemovergangen).
- Multi-lettergreep lyrics op één noot → recite `( … )`; lone extender →
  lege recite `()` (lone `)~` is impliciet); trailing `.` gestript.
- Default `--pitch ag-vsa` + `--octave-style @oct`: per systeem eerste noot
  a–g **relatief** (`Bb`, niet `Bb4`), daarna EHM, a–g-eindanker; daarna
  **kuiser-normaalvorm** (canonieke `~` op L, bars sync, kolommen inclusief
  `&` in melisma: spaties rond `&` toegestaan en semantisch neutraal, zodat
  L- en stem-`&` in dezelfde editor-kolom staan). Faalt kuiser op validatie:
  alsnog kolom-/maatstreep-align. `--octave-style none` → wetenschappelijke
  cijfers; `--no-align` slaat kuiser over maar blijft slots en maatstrepen
  uitlijnen.
- Score → `.mvsa`: alleen `mxl mvsa` / `mscz mvsa` (geen `mvsa import`; bron = eerste token).
- `abc` blijft alias van `a-g`. Pyphen-warnings via `kuiser` zijn advies.

**Criterium (gehaald):** roundtrip `mvsa → mxl → mvsa` pitch-equivalent op
`alleluia-toon-8.canonieke.mvsa` sectie `schets2-oct-doremi` voor `--pitch
doremi`, `a-g` en `vsa` (`tests/test_mvsa_import.py`). Bij `--pitch ag-vsa`
(default) en `--pitch vsa` plakt import a–g-eindankers op de laatste
maatstreep van elk LSATB-systeem (relatief bij `@oct`, cijfer bij `none`;
check-only; `MVSA-BAR-ANKER` bij mismatch na edits). Niet bij `doremi` / `a-g`.

### Stap 5 — Bron-commands + man-pagina’s ✅

Top-level console-scripts + `scripts\*.cmd`:

| Command             | Bron               | Acties                                                                        |
| ------------------- | ------------------ | ----------------------------------------------------------------------------- |
| `mvsa`              | `.mvsa`            | validate, mxl, mscz, pdf, mp3, ogg, wav, normalize, transpose, kuiser         |
| `mxl`               | `.mxl`/`.musicxml` | mvsa; mscz; validate; normalize                                               |
| `mscz`              | `.mscz`            | mvsa; mxl; **text** (lyrics, geen mvsa); **compare**                          |
| `vsa text`          | meerdere           | platte tekst incl. MusicXML / `.mscz`                                         |

**Criterium (gehaald):** `mvsa -h`, `mxl -h`, `mscz -h` tonen matrix-acties;
man-pagina’s `docs/reference/cli/{mvsa,mxl,mscz}.md`.

---

## 6. Bewust later / buiten slice

- Blokhergebruik `@voices`, overlays A/T/B t.o.v. S
- Native MSCZ-schrijver voor willekeurige mvsa (tenzij stap 3 faalt zonder)
- Parallelle lyrics (`L1` als lyric number 2) — **fase 2 gedaan** in
  [kerkslavisch-transliteratie](kerkslavisch-transliteratie.md); resterend:
  `L'`-syntax / blokhergebruik
- Volledige MuseScore- of MusicXML-formaatdefinitie
- Verplichte dubbele extensies in alle outputs

---

## 7. Succescriteria (programma)

- Spec/plan: canonieke keuzes en CLI staan hier (niet alleen in chat).
- Roundtrips waar haalbaar; anders pitch/duur-equivalentie.
- `.mxl` blijft playback-vriendelijk (bestaande profielen / pitfalls).
- `.mscz` bruikbaar in partituur-workflow.
- `examples/mvsa/` blijft `mvsa validate`-groen; nieuwe fixtures in
  `generated/`.
- Geen scope-creep op blokhergebruik.
