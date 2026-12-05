# Partituur-SVG uit `.mvsa` of `.mscz` (koormap-brug)

Afgeleide **kale partituur-SVG**, inhoudshoogte na trim. Alleen muziek —
**geen** titel, copyright, colofon. Start: [contract-index](contract-index.md).

## Identiteit

| Veld     | Waarde                                     |
| -------- | ------------------------------------------ |
| Extensie | `.svg` (sibling `{bron}.svg`)              |
| Rol      | Standaardproduct (meta-key `svg`)          |
| Sibling  | bijv. `lied.mvsa.svg`, `lied.mscz.svg`     |
| Wanneer  | Scherm-fallback + bouwsteen `index.md.pdf` |

Productvorm: **één tall-SVG** (compact Style), geen A4-bladreeks.

## Canoniciteit

Canoniek = layout `muziek` / compact tall; blad-chrome gestript. C1–C4:
[contract-index §C\*](contract-index.md#canoniciteit-en-conversiegates-c).
Layout: [`.mscz` layoutprofielen](mscz.md#layoutprofielen---layout).

## Inhoud en metadata

Geen frontmatter. Default witte achtergrond; `--transparent` leeg.

## Syllabificatie

Underlay volgens MuseScore/OSMD/eigen-pad. **Contract (L3/K4):** een
partituur-SVG (`.mvsa.svg`, `.mscz.svg`, en `--engine eigen`) toont
**alle** lettergreep-streepjes — ook binnen recite (`wor-de ge-hei-ligd`)
en bij melisma’s (`ko_-me_`), net als `.mvsa.mxl`. De afgeleide `.vsa.svg`
toont ze juist **niet** ([vsa-svg](vsa-svg.md)).
Schermstrip waar van toepassing — [syllabificatie](syllabificatie.md).
Lyric-bboxes niet aan elkaar plakken (trailing space / postprocess).

## Melisma en binding

S13 / R7 via partituurketen; OSMD- en eigen-pad: zelfde bedoeling.

## Transliteratie

Standaardproduct-SVG: zie [translit-svg](translit-svg.md).
`--engine eigen --translit`: tweede lyric-laag in hetzelfde SVG
(schrift `latn` / `cyrl`).

## Stemmen en partijen

SA/TB zoals partituur-bron.

## Leesbaarheid

Trim `viewBox` op getekende inhoud; lyric-spacing ~0,45 spatium na export.
OSMD: S8 A1-adapter — [osmd-s8-recite](../plans/osmd-s8-recite.md).
Eigen schilder: Source Sans 3; letterhoogte ≈ 2,6 × balkstap (L2/K1;
default ≈ 23 pt zangtekst / 22 pt cues bij `SP=12`). Horizontaal (O1–O10):
soft hyphen midden tussen glyph-randen (na extender: tussen streep-einde en
volgende greep); noten/lyrics verdelen beschikbare maatbreedte; witruimte
bij maatstrepen; systemen even breed **inclusief de laatste** (O4/S7/L5);
balklijnen zwart 0,11 sp; voortekening gecentreerd tussen sleutel en eerste
maatstreep; zijpad links=rechts ≈ ½ nootafstand (gemeten vanaf inkt);
`@tekst`-baseline op denkbeeldige 6e balklijn (hoger als iets daarboven uitkomt); uitvoeringsaanwijzingen, sprongtekens en volta gestapeld boven de bovenbalk (O26–O33); systeemafbreuk alleen tussen
complete maten; mol/kruis met witruimte t.o.v. de vorige noot;
lettergreep-glyphs houden `LYRIC_GAP` tussen randen ook ná die verdeling
(O10; mscz-leesbaarheid reviewpunt 2 / P3a); O12: kolomminima uit duur/punt/
voorteken (+ lyrics en EHM/ELM-breedte in VSA-beelden), zichtbaar wit tussen
naburige inkt, surplus gelijk over alle noten (ook melisma); O6-zijpad tot de
inkt ≈ ½ nootafstand (O3-vloer); ook na uitrekken (O4); regelafbreuk op
`--system-width` (default 1270) of `@nieuw-systeem` (O8);
binnen elk segment tot `@nieuw-systeem` dichtheidsbalans (**O16**: min.
één-maat-systemen, daarna gelijke vulgraad); **O17**: eerste nootkop
2,5 SP na de voortekening (rekt niet mee bij surplus); **O23**: lijndiktes,
hulplijnen en boogdikte als in het MuseScore-product; **O24**: balkhoogte als
daar; **O25**: boogvorm en ties; **O18**: slurs net binnen het stokuiteinde
of buiten de kop; **O19**: binnen een
woord bij melisma alleen koppelteken(s), verlengstreep alleen ná de
laatste lettergreep van het woord; **O14**: vrije EHM/ELM-strook
(stuk-brede hoogte, gelijk per systeem; gestapelde EHM wit ≥ 2× dikte);
**O6**: L=R per maatstreep (inkt zonder bogen/ties/extenders), ≈½
nootafstand; **O13**: ELM-x-breedte variabel (`_`/`__` volle streep zelfde
breedte 1,25×–2,4×; half alleen uit `.` in `_.`/`-.`/`~.`), EHM blijft 1,5×
(O15) —



[eigen-partituur-svg (O1–O33)](eigen-partituur-svg.md).
EHM/ELM volgen de melodiestem (`meta.melodie`, default `S`; §4.2);
EHM-breedte = **1,5×** zwarte nootkop (**O15**); ELM-breedte variabel
(**O13**: `_`/`__` volle streep zelfde breedte 1,25×–2,4×; half alleen uit `.`);
**O14** reserveert boven/onder de zangtekst een vrije strook (hoogste
stapel in het stuk, gelijk in elk systeem; stokken/koppen/bogen raken
`/5`/`\\5` niet); **O20** balanseert verticale witruimte op werkelijke
inkt (balk↔strook ≈ 0,75 SP, systeemspleet ≥ 1,5 SP); **O21** houdt
alt/tenor-stokken minimaal 2,5 SP (S/B ongewijzigd); **O22** gebruikt
echte Source Sans 3 advance-widths voor tekstbreedtes. (Kale `.vsa`-SVG
ongewijzigd.)
Systeembegin (S18/S10): rechte **haak** (Leland `bracketTop`/`bracketBottom`,
geen accolade-brace), beginmaatstreep 0,18 sp over beide balken, maatnummer
in Edwin Italic links op die streep (baseline `yTop - 1,90 sp`).
Muziektekens: alle Leland-contouren (K2: koppen, sleutels, vlaggen,
punten, herhaalpunten, voortekens, haak).
Slotstreep dun+dik aan het eind (S9). Overbindingen volgen Score-IR
`tieStart`/`tieStop` inclusief ketens (S1). Unisono (O11/M6): gedeelde kop alleen bij gelijke kopvorm+stippen;
anders koppen (vrijwel) volledig naast elkaar, stip vrij, kolom breed
genoeg. Seconde (O11): S/T op de kolomas, A/B naar rechts zonder
kopoverlap (verschuiving alleen uit kopbreedtes); punten in één kolom
rechts van de meest rechtse kop; lyrics/EHM/ELM op de as; O6/O12/bogen
rekenen met verschuiving én puntkolom. Melisma-slur en tie: gevulde boog, spits, midden
~0,29 sp (S13/L4/S2, **O23**, **O25**); slur net binnen het stokuiteinde of buiten
de kop (**O18**), tilt tot tussenstokken vrij blijven; tie dichter bij de kop
dan de slur. Verlengstreep alleen ná woord-eindlettergreep (**O19**);
binnen een woord bij melisma alleen soft hyphen (L3/O1).

## Herkomst

Merge key `svg` in [products-meta](products-meta.md) voor
`musescore`/`osmd`. `--engine eigen` schrijft **geen** products-meta.

## Conversies

| Bron    | CLI                                                                          |
| ------- | ---------------------------------------------------------------------------- |
| `.mvsa` | [`mvsa svg`](../reference/cli/mvsa.md#mvsa-svg) (default compact)            |
| `.mscz` | [`mscz svg`](../reference/cli/mscz.md)                                       |
| OSMD    | `mvsa svg --engine osmd` (Score-IR → from-ir → headless OSMD)                |
| Eigen   | `mvsa svg --engine eigen` (Score-IR → eigen schilder; geen standaardproduct) |

## Validatie

Visueel + versheid; S8 bij `--engine osmd`; eigen: `tests/test_eigen_svg.py`.

---

## Recite / OSMD / eigen (type-specifiek)

`--engine osmd`: Score-IR → [from-ir](from-ir.md) →
[`scripts/osmd-svg`](https://github.com/orthodox-ronl/VSA-tooling/tree/main/scripts/osmd-svg)
(S8 spacer-hide + breve-pad). Scherm-hoofdpad site: OSMD-embed
([kale-muziek-svg](../plans/kale-muziek-svg-en-uitgaven.md) §4).

`--engine eigen`: Score-IR → `vsa.eigen_svg` met `--view notes` /
`vsa-notes` / `vsa`. Sibling `lied.mvsa.eigen-….svg`. Geen vervanging van
`lied.mvsa.svg`. Soft hyphen: L3/K4 (welk streepje) + **O1** (midden tussen
glyph-randen).

```cmd
cd /d C:\Git\orthodox-ronl\VSA-tooling
scripts\mvsa.cmd svg examples\mvsa\1a-vredeslitanie.mvsa -o generated\spike-svg\1a-muziek.svg
scripts\mscz.cmd svg generated\spike-mscz\1a.mscz -o generated\spike-svg\1a-from-mscz.svg
mvsa svg examples\mvsa\1a-vredeslitanie.mvsa -o generated\spike-svg\1a-osmd.svg --engine osmd
mvsa svg examples\mvsa\1a-vredeslitanie.mvsa --engine eigen --view vsa-notes
```

## Zie ook

- [score-ir](score-ir.md) · [`.mscz`](mscz.md) · [vsa-svg](vsa-svg.md)
- [eigen-partituur-svg](../plans/eigen-partituur-svg.md)
- [Formaten & CLI — overzicht](index.md)
