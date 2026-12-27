# Validatie (draft)

**Status:** draft v0.

## CLI

```cmd
cd /d C:\Git\orthodox-ronl\VSA-tooling
mvsa validate examples\mvsa
mvsa validate examples\mvsa\alleluia-toon-8.mvsa
mvsa score-ir examples\mvsa\kleine-intocht-zondag-hemelum.mvsa --musicxml
```

`validate`: exitcode `0` = geen errors (warnings mogen). Exitcode `1` = minstens één error.

`musicxml`: exporteert SATB MusicXML (`.mxl` of `.musicxml`). Faalt als validate
errors heeft. Alleen primaire `L` als lyric-laag; geen blokhergebruik.

## Ernst (voorstel)

| Niveau      | Gebruik                                                        |
| ----------- | -------------------------------------------------------------- |
| **error**   | Structuur of sync klopt niet; verdere verwerking onbetrouwbaar |
| **warning** | Canonieke vorm geschonden maar eenduidig herstelbaar           |
| **info**    | Stijladvies                                                    |

## Structuur

1. Elke LSATB-inhoudsregel begint met een geldige
   [regelidentifier](syntax.md#regelidentifier): `stemidentifier` + optionele
   EHM + `:`. De stemidentifier is `[A-Za-z0-9_-]+` en eindigt niet op `_` of
   `-`. Begint die met `L`/`l`, dan is het een lyrics-regel; anders een
   stemregel. Een EHM op een lyrics-regelidentifier (`L/:`) is een **error**.
2. Binnen een sectie hebben alle LSATB-systemen dezelfde lyrics-regels in
   dezelfde volgorde. De stemregels staan in het hele bestand in dezelfde
   onderlinge volgorde (**error** `MVSA-MARKERS`); een extra stem mag in een
   systeem ontbreken (regel 2b).
3. Elk LSATB-systeem eindigt op elke LSATB-regel met `|` of `||` (of
   toegestane specialisatie).
3a. Een **lege regel** binnen of direct na LSATB-inhoud **eindigt** het lopende
    LSATB-systeem. Lege regels horen dus **niet** tussen `L:` en `S:` van
    hetzelfde systeem; wél tussen twee systemen (primaire scheiding). Optioneel
    mag `@---` (met commentaar) of een andere directive hetzelfde doen.
    `#`-commentaar mag wél tussen markers van hetzelfde systeem.
4. Een **adresseerbare sectie** (`@sectie` of de impliciete sectie) eindigt
   door: (a) een nieuwe `@sectie`; of (b) EOF; of (c) sluiten van een
   `::: mvsa-notatie` / `::: mvsa`-fence. **`||` / `:||` sluit geen sectie**
   (wel dubbele maatstreep / pauze). Geen warning
   `MVSA-SECTIE-IMPLICIT`. Speelblokken (`@blok`): idem tot volgend `@blok`
   of EOF (zie [Speelplan](speelplan.md)).
5. `@sectie` *id* voldoet aan `[a-z][a-z0-9_-]*`.
5a. `@blok` / `@speelplan`: zie [Speelplan](speelplan.md). Eén `@speelplan` per
    bestand; **nu** geen `@sectie`/anonieme muziek naast een speelplan
    (later: plan binnen één sectie); geen herhaalstrepen in speelplan-blokken.
    `--section` selecteert alleen `@sectie`-ids, nooit `@blok`.

2a. De naam van een stemregel begint met `S`, `A`, `T` of `B`
    (**error** `MVSA-STEM-LETTER`). Meer regels met dezelfde letter zijn
    gesplitste stemmen; meer dan vier stemmen op een notenbalk is de **error**
    `MVSA-STEM-SPLIT`. Zie
    [Syntax — regelidentifier](syntax.md#regelidentifier).

2b. Elk systeem heeft de **lead** van elke letter die in het bestand voorkomt
    (**error** `MVSA-STEM-LEAD`). De lead is de regel die alleen de letter heet
    (`B`), en anders de eerste stem met die letter in het bestand. Ontbreekt een
    andere stem (`B2`), dan zingt zij in dat systeem mee met haar lead.

## Sync

6. Per maat: alle lyrics-regels en alle stemregels hebben hetzelfde aantal
   lengte-posities (recite = 1; melisma-slots tellen mee).
7. Parallelle lyrics (`L` en `L1` in hetzelfde systeem) hebben per maat dezelfde
   positietelling.
8. Elk hoogte-slot op een stemregel is een geldig hoogte-token (EHM, absolute
   toon/laddergraad, of aanhouden `-`/`~`). L-duur-ELM’s zoals `_` op de stem
   zijn een **error** (`MVSA-HOOGTE`), met marker, maat, positie en slot.
8a. Optioneel eindanker direct na een maatstreep (geen spatie): zie
   [Syntax — eindanker](syntax.md#eindanker-aan-de-maatstreep). Ongeldige anker-
   tekst of mismatch met de berekende lopende toon: **error** (`MVSA-BAR-ANKER`).
   Een kale streep is geen anker. Lyrics-regels met een anker-suffix: error.
8b. Uitvoeraanwijzingen op `L:` (`[…]`): alleen actieve tokens (`[//]` of
   `[//`+geldige ELM`]`, `[adem]`, `[ferm]`, dynamiek `ppp`–`fff`,
   `[cresc]`/`[/cresc]`, `[dim]`/`[/dim]`, `[rit]`, `[atempo]`). Onbekend
   token (incl. ongeldige cesuur-ELM), ontbrekende `]`, after-mark zonder
   voorafgaande lettergreep, before-mark zonder volgende lettergreep, of
   wees-/geneste cresc/dim-span: **error** (`MVSA-MARK`). Marks tellen niet
   mee in de sync (punt 6). Zie [uitvoeraanwijzingen](uitvoeraanwijzingen.md).

## Directives / keywords

9. Onbekende `@`-keywords (geldige vorm, niet in
   [Keywords](keywords.md)): **warning**. Ongeldige keyword-vorm (bijv. `@1foo`):
   ook **warning**. Gedefinieerd in v0: sticky (`@do`, `@mode`, `@oct`,
   `@start`), `@melodie`, layout (`@tekst`, `@nieuw-systeem`, `@sectie`, `@blok`,
   `@speelplan`, `@---`), actieve metadata (`@title`, `@ondertitel`,
   `@composer`, `@tekstdichter`, `@arrangeur`, `@vertaler`, `@bron`,
   `@copyright`), en gereserveerde metadata (`@toon`, `@taal`, `@genre`,
   `@opmerkingen`).
10. Sticky / `@tekst` / metadata met ongeldige waarde: **error**
    (`MVSA-META` voor string-metadata, `MVSA-MELODIE` voor `@melodie`). `@nieuw-systeem` / `@systeembreuk`
    (of verouderd `@mscz-newline`) met argumenten: **error**. `@tekst` of
    `@nieuw-systeem` zonder volgend LSATB-systeem:
    **warning**.

## Canonieke vorm (warning)

11. Ontbrekende woordstreepjes binnen een woord, of streepjes tussen woorden:
    `mvsa kuiser` waarschuwt via Pyphen (alleen Latijnse lettergrepen) wanneer
    de splitsing **exact** overeenkomt (ontbrekend), zonder een volgend
    hoofdletter-woord vast te plakken. Streepje tussen twee hoofdletter-woorden
    zonder Pyphen-breuk: aparte warning. Liturgische / niet-Latijnse splits
    blijven stil.
12. Maatstrepen niet op alle LSATB-regels herhaald terwijl de kuiser ze eenduidig
    had kunnen syncen — of, na `mvsa kuiser`, alsnog inconsistent: error.

## Buiten v0-validatie / export-beperkingen

- Volledige controle op enharmonische/`#`/`b`-spellingen t.o.v. `@mode` (norm
  staat in [Syntax — kruis en mol](syntax.md#kruis-en-mol); tooling volgt
  gefaseerd);
- Muzikale “juistheid” t.o.v. een blad (alleen telling en vorm bij validate);
- blokhergebruik-referenties (`@voices`, `L'`, deelbereiken);
- parallelle lyric-nummers (`L1` als tweede `<lyric number>`);
- MSCZ-export.
