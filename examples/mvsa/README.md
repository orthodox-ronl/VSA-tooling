# mvsa-experimenten

De map `examples/mvsa` is **geen** invoer voor `vsa validate` (eenstemmig).
Wel:

```cmd
cd /d C:\Git\orthodox-ronl\VSA-tooling
mvsa validate examples\mvsa
mvsa mxl examples\mvsa\kleine-intocht-zondag-hemelum.mvsa --section schets-a-bladcijfer -o generated\intocht-a.mxl
```

De `.mvsa`-bestanden volgen de draft-spec
[`docs/specification-mvsa/`](../../docs/specification-mvsa/README.md).
Achtergrond:
[`docs/plans/mvsa-v0-syntax.md`](../../docs/plans/mvsa-v0-syntax.md).

Open de `.mvsa`-bestanden in VSCode met een **monospace**-lettertype.

Tijdelijke afgeleiden (later weer weg, niet committen): naast elk
bronbestand kunnen `*.mvsa.mvsa` (normalize, default **preserve** =
dezelfde noteernamen), `*.mvsa.mxl` en `*.mvsa.mscz` staan.
**Overschrijf de originelen niet.** Lokaal bouwen: `make.cmd naam` of
`make.cmd all`. Een partituur-PDF hoort daar niet bij; die maak je
alleen bewust met `mvsa pdf` (MuseScore 4).
Leesbaarheid: [MSCZ-leesbaarheid](../../docs/formats/mscz-leesbaarheid.md).

| Bestand                              | Wat je ziet                                                                              |
| ------------------------------------ | ---------------------------------------------------------------------------------------- |
| `alleluia-toon-1.mvsa`               | `@speelplan 1,2,1,2,1,3` → volta op partituur                                            |
| `alleluia-toon-2.mvsa` … `8.mvsa`    | Eén doorlopende cadens (geen speelplan)                                                  |
| `1a-vredeslitanie.mvsa` | Open herhaling met `\|:` … `: | ` (geen speelplan); blad én Coria via MusicXML-`<repeat>` |
| `3-eerste-kleine-litanie.mvsa`         | Korte litanie, antwoorden één keer uitgeschreven                                       |
| `kleine-intocht-zondag-hemelum.mvsa`   | Omzetting VSA-demo MusicXML; absolute `bb4`/`g3`                                       |
| `trisagion-8a-slav-hemelum.mvsa`       | `@speelplan` → Segno / Fine / D.S. al Fine                                             |
| `gesplitste-stemmen-mini.mvsa`        | Gesplitste bas (`B` en `B2`) op een balk                                                  |
| `translit-ksl-mini.mvsa`              | Kerkslavisch; export met `--translit` → Latijns schrift als lyric number 2                     |
| `translit-nl-mini.mvsa`               | Nederlands; export met `--translit` → Cyrillisch schrift als lyric number 2                   |
| `translit-parallel-l1-mini.mvsa`      | `L` + `L1` → lyric number 1 + 2 (handmatige parallelle laag)                           |
| `translit-gemengd-taal-mini.mvsa`     | `@taal nl` / `@taal ksl` + `--translit` (gemengde passages)                           |
| `translit-coria-custom-ids-mini.mvsa` | Vrije ids (`Lap`/`Sop`/`Bas`) + `@taal`/`@oct`; Coria `--translit-as-parts`          |
| `uitvoeraanwijzingen-demo.mvsa`        | Kort oefenstuk: `[p]`/`[f]`, cresc/dim, `@tempo`, `[rit]`/`[atempo]`, cesuur/adem/ferm |

**Translit exporteren:** `--translit` = lyric 2 op dezelfde noten
(`mvsa mxl` / `mscz` / `pdf` / `svg`). `--translit-as-parts` = Coria-keuze-parts
`{stem} ({label})` (alleen `mvsa mxl`). Zie
[`docs/reference/cli/mvsa.md`](../../docs/reference/cli/mvsa.md#mvsa-mxl),
[productbesluiten](../../docs/plans/kerkslavisch-transliteratie.md#5a-besluiten-productmodel-nu)
en [`@taal`](../../docs/specification-mvsa/keywords.md#taal).

**Speelplan vs `|:…:|`:** vaste klinkende volgorde → één `@speelplan` met
`@blok` (Coria schrijft uit; blad: volta / herhaling / D.S. of expand). Open
litanie-herhaling (N onbekend) → `|:…:|` zonder speelplan. **Sectie** =
adresseerbaar deel (`--section` / bibliotheek-fragment); **blok** = alleen
speelplan. Nu: `@sectie` en speelplan niet in hetzelfde bestand; later mag
een plan binnen één sectie. Bestand zonder `@sectie` = één impliciete sectie.

Canonieke vorm (draft): woordstreepjes tussen lettergrepen van hetzelfde woord;
maatstrepen op alle LSATB-regels; systemen eindigen op `|` of `||` (gegenereerde
output heeft vaak `||` als dubbele streep — dat is **geen** `@sectie`-grens);
tussen **speelblokken** is `||` geen eis. **Lege regel** tussen vscode-systemen
(geen `@---` nodig).
