# `vsa mxl` — vervallen

Het commando `vsa mxl` (alias `musicxml`), `mvsa mxl` en `mscz mxl` bestaan
niet meer. Ze maakten een apart afspeelbestand (`*.mxl`) voor de Coria-speler.
Coria is uitgefaseerd: de oefenspeler van de bibliotheek en de mp3-export
gebruiken dezelfde partituurversie.

Gebruik in plaats daarvan:

| Wil je                         | Commando                                   |
| ------------------------------ | ------------------------------------------ |
| MusicXML uit een notatiebron   | `vsa score-ir lied.vsa --musicxml`         |
|                                | `mvsa score-ir lied.mvsa --musicxml`       |
| Met transliteratie (laag 2)    | `mvsa score-ir lied.mvsa --musicxml --translit` |
| Alle producten tegelijk        | `vsa products`, `mvsa products`            |

Het resultaat is `*.from-ir.musicxml`; zie [from-ir](../../formats/from-ir.md).
Conversies met MusicXML als *bron* (naar `.mvsa` of `.mscz`) staan onder
[`mxl`](mxl.md).
