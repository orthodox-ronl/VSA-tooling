# `mxl` — conversies met MusicXML als bron

Top-level CLI voor bronbestanden `.mxl` / `.musicxml` / `.xml`.
Conventie: **`mxl {doeltype}`** (bronextensie → doelextensie).
Zie het conversieplan:
[mvsa-conversions](../../plans/mvsa-conversions.md).

**`mxl mvsa`** maakt een **werkbank-bewerkvorm** — niet ongewijzigd als
catalogusbron gebruiken. De output begint met een ASCII-waarschuwingsbanner.
Details: [`.mvsa` — score naar mvsa](../../formats/mvsa.md#score-naar-mvsa).

**Invoer:** `path` mag één bronbestand **of** een map zijn (recursief). Bij
meerdere bronnen: sibling- of in-place-output per bestand; `-o` alleen bij
precies één bron. Zie [Invoer bestand of map](input-pad.md).

## Synopsis

```text
mxl [-h] {mvsa,mscz,kuiser} …
mxl mvsa [-h] [-o OUTPUT] [--pitch {doremi,a-g,vsa,ag-vsa}] [--do PITCH]
         [--octave-style {@oct,none,marker}] [--section SECTION] [--no-align] path
mxl mscz [-h] [-o OUTPUT] [--musescore PATH] path
mxl kuiser [-h] path…
```

## Subcommando's

| Subcommando | Doel                                                                                                                                     |
| ----------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| `mvsa`      | Naar `.mvsa`: direct SATB P1–P4. Default: `<bronnaam>.mvsa` (bijv. `lied.mxl.mvsa`).                                                     |
| `mscz`      | Naar checklist-`.mscz`: eerst partituur-layout (SA/TB), dan MuseScore. Default: `<bronnaam>.mscz` (bijv. `lied.mxl.mscz`).               |
| `kuiser`    | Nog geen spec → foutmelding ([kuiser.md](../../formats/kuiser.md)).                                                                      |

**`mvsa`-opties** (`--pitch` default `ag-vsa`, `--octave-style` default `@oct`
= relatieve a–g; `none` = bladcijfers; `--no-align`, soft-wrap ~80,
eindankers bij `ag-vsa`/`vsa`, kuiser-normaalvorm inclusief `&`-kolommen met
padding-spaties rond `&`): zie
[score naar mvsa](../../formats/mvsa.md#score-naar-mvsa). Bij complexe lyrics
soms `--no-align`; sync-telling blijft leidend. Default `--section schets`; bij dubbele
maatstrepen in de score worden het genummerde secties `s1`, `s2`, ...
Teksten boven de balk worden `@tekst`.

## Voorbeelden

```cmd
mxl mvsa generated\alleluia-schets2.mxl
mxl mvsa generated\alleluia-schets2.mxl -o generated\from-mxl.mvsa
mxl mvsa generated\alleluia-schets2.mxl --pitch doremi -o generated\from-mxl.mvsa
mxl mvsa generated\alleluia-schets2.mxl --pitch vsa -o generated\from-mxl.vsa.mvsa
mvsa validate generated\from-mxl.mvsa
mxl mscz generated\alleluia-schets2.mxl -o generated\from-mxl.mscz
```

Via repo-script (zonder globale install):

```cmd
scripts\mxl.cmd -h
```

## Zie ook

- [Invoer bestand of map](input-pad.md)
- [`mvsa`](mvsa.md) — bron `.mvsa`
- [`mscz`](mscz.md) — bron `.mscz` (`mscz mvsa`)
- [`vsa mxl`](musicxml.md) — vervallen; zie `score-ir --musicxml`
- [`vsa text`](text.md) — platte gezongen tekst uit `.mxl` / `.musicxml` (zoekindex)
- [`vsa audio`](audio.md) — mp3 uit de partituurversie
