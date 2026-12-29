# `*.from-ir.musicxml` — MusicXML uit Score-IR

MusicXML geëmit uit [Score-IR](score-ir.md). Dit is **de** partituurversie:
de oefenspeler van de site, de mp3's en de knop **Inzet** (beginnoten) lezen
allemaal dit bestand. Het scherm tekent de
[eigen muziekrenderer](eigen-partituur-svg.md) uit Score-IR. Een apart
afspeelbestand (`*.mxl`) bestaat niet meer. Start: [contract-index](contract-index.md).

## Identiteit

| Veld     | Waarde                                                         |
| -------- | -------------------------------------------------------------- |
| Extensie | `.from-ir.musicxml`                                            |
| Rol      | Standaardproduct (meta-key `from-ir`)                          |
| Sibling  | `{bron}.from-ir.musicxml` (bijv. `lied.mvsa.from-ir.musicxml`) |
| Wanneer  | Oefenspeler, mp3, Inzet / `--musicxml` bij `{straat} score-ir` |

## Canoniciteit

Canoniek = bedoelde printvorm uit Score-IR (S8/S13 e.d.), niet M\* Coria.
C1–C4: [contract-index §C\*](contract-index.md#canoniciteit-en-conversiegates-c).
Hubs: [partituur-ir](../plans/partituur-ir.md) ·
[eigen-partituur-svg](eigen-partituur-svg.md) (S8-beeld).

## Inhoud en metadata

| Onderwerp   | Regel          |
| ----------- | -------------- |
| Frontmatter | n.v.t.         |
| Encoding    | UTF-8 MusicXML |

## Syllabificatie

Syllabic / underlay volgt Score-IR (zelfde informatiedichtheid als blad;
R8-achtige underlay waar van toepassing). Soft `-` niet als losse eis in
dit XML-bestand.

## Melisma en binding

| Id  | Regel                                                |
| --  | -----                                                |
| S13 | Compacte same-pitch eindvorm (niet I1-tussenbestand) |
| S8  | Spacers / breve-markers voor recite-print            |

## Transliteratie

Met `--translit` (`mvsa score-ir`, en de producten) staat de omzetting als
tweede tekstlaag in elke noot: `<lyric number="2">` (IR `layers["2"]`). De
speler kiest daarmee Latijns of Cyrillisch schrift; er is geen apart
translit-bestand meer.

## Afspeelmarkeringen

De speler en de mp3-export lopen dezelfde route (herhalingen, voltas, D.S./D.C.,
adempauzes). Daarvoor staat in het bestand:

| Onderwerp          | Vorm                                                                 |
| ------------------ | -------------------------------------------------------------------- |
| Tempo en wijziging | `<sound tempo>` / metronoommerk per maat                             |
| Herhaling, volta   | gewone `<repeat>` en `<ending>` (met aantal herhalingen)             |
| Pauze              | `other-direction` `pauze` (stil na de maat) of `pauze-na-herhaling`  |
| Eén stem (`.vsa`)  | één partij; geen meerstemmige indeling                               |

Het aantal tellen van een pauze is `PAUZE_TELLEN` in `src/vsa/score_route.py`
(Python-spiegel van de route in `static/oefenspeler/kern.js` van de bibliotheek).

## Stemmen en partijen

Zoals in Score-IR (SATB-structuur van de bron).

## Leesbaarheid

Scherm ≠ A4-blad. Emit-markers (spacer `stem/notehead none`, breve): zie
[score-ir](score-ir.md). Het scherm tekent S8 zelf, uit Score-IR
([eigen-partituur-svg](eigen-partituur-svg.md) §Recite).

## Herkomst

Merge key `from-ir` in [products-meta](products-meta.md).

## Conversies

| Richting              | CLI                                          |
| --------------------- | -------------------------------------------- |
| Notatiebron → from-ir | `{straat} score-ir … --musicxml`             |

## Validatie

Checklist S8/S13 via IR-keten; bibliotheek schermpad-controles.

---

## Recite / print-collapse (type-specifiek)

Zelfde bedoeling als partituur (S8), andere emit dan MuseScore-`.mscz`.
Er is geen aparte playback-explode meer; de route staat in de markeringen hierboven.

## Zie ook

- [score-ir](score-ir.md) · [mvsa-svg](mvsa-svg.md)
- [Formaten & CLI — overzicht](index.md)

## Beginnoten

`vsa.beginnoten` leest de beginnoten voor de inzet; consumenten rekenen dit
niet zelf uit.

| Bron | Uitkomst |
| ---- | -------- |
| `*.from-ir.musicxml` met twee partijen | Eerste klinkende noot van S (deel 1, `voice` 1), A (deel 1, `voice` 2), T (deel 2, `voice` 1) en B (deel 2, `voice` 2). Rusten tellen niet. Ontbreekt een stem: geen uitkomst. Met het veld `vsa-stemmen` (gesplitste stemmen) komt elke extra stem, bijv. `B2`, direct na zijn letter. |
| `.vsa` | Eerste noot van de melodie, zonder stemletter. |

Per noot: de Nederlandse notennaam zonder octaaf (`A`, `Es`, `Fis`, `Bes`,
`B`) en de laddergraad `do re mi fa so la ti`, met `b` of `#` ervoor bij een
toon buiten de ladder. Do is bij MusicXML de majeurtoon van de voortekens en
bij `.vsa` de `do` uit de frontmatter (standaard F4).

Octaaf (`Beginnoot.octaaf`): hoeveel octaven de noot boven (`1`) of onder
(`-1`) het do-octaaf staat (van do tot en met ti); `0` = erin. Het do-octaaf
begint bij MusicXML met do in het octaaf van de centrale C (C4–B4), bij
`.vsa` met de `do` uit de frontmatter.

Toonsoort (`toonsoort_uit_musicxml`, `toonsoort_uit_vsa`): bijv. `F majeur`.
Bij MusicXML de majeurtoon van de voortekens (voortekens alleen zeggen niets
over mineur). Bij `.vsa` de `do` met `mode` `major` (majeur) of `minor`
(mineur); bij een andere mode geen toonsoort.
