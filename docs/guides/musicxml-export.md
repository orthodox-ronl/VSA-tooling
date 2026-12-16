# MusicXML exporteren

Je zet [VSA-notatie](@bron) om naar MusicXML met het commando `score-ir`:

```cmd
vsa score-ir lied.vsa --musicxml
mvsa score-ir lied.mvsa --musicxml
mvsa score-ir lied.mvsa --musicxml --translit
```

Het resultaat is `lied.vsa.from-ir.musicxml` (of `lied.mvsa.from-ir.musicxml`).
Dat is **de partituurversie**: de oefenspeler van de bibliotheek, de mp3-export
en de knop Inzet lezen allemaal dit bestand. Het bevat tempo, herhalingen,
voltas, pauzes en, met `--translit`, de omzetting als tweede tekstlaag.
Zie [from-ir](../formats/from-ir.md).

Voor alle producten in één keer: [`vsa products`](../reference/cli/products.md)
of `mvsa products`.

> Het eerdere commando `vsa mxl` (met Coria-playback-`.mxl`) bestaat niet meer.
> Coria is uitgefaseerd; zie [`vsa mxl`](../reference/cli/musicxml.md).
