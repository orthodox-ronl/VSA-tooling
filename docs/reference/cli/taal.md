# `vsa taal` — taal in de frontmatter

Vult of controleert het veld **`taal`** in de YAML-frontmatter van `.vsa` /
`.mvsa`. Regels en begrippen: [Taal en schrift](../../formats/taal-en-schrift.md).

## Synopsis

```text
vsa taal [-h] [--check] [--dry-run] path [path …]
```

## Gedrag

| Modus       | Betekenis                                                       |
| ----------- | --------------------------------------------------------------- |
| (default)   | Vult een ontbrekende `taal` in; een bestaande waarde blijft.    |
| `--dry-run` | Toont wat ingevuld zou worden; schrijft niets.                  |
| `--check`   | Schrijft niets; exit **1** als `taal` ontbreekt.                |

De waarde volgt uit de gezongen tekst: een `@taal`-aanduiding gaat voor, anders
is Latijns schrift `nl` en Cyrillisch schrift `ksl`. Meer talen worden een
lijst, bijvoorbeeld `taal: [nl, ksl]`. Alleen die ene regel wordt toegevoegd.

Exit **1** ook als een aanduiding het schrift tegenspreekt, of als er geen
gezongen tekst is om de taal uit af te leiden.

Bij een map worden onderliggende mappen met de naam `input` overgeslagen. Geef
je zo'n map of bestand zelf op, dan wordt het wel verwerkt.

## Voorbeelden

```cmd
cd /d C:\Git\orthodox-ronl\bibliotheek
vsa taal content-source\catalogus --dry-run
vsa taal content-source\catalogus --check
```

## Zie ook

- [Taal en schrift](../../formats/taal-en-schrift.md)
- [`vsa zoektekst`](zoektekst.md)
