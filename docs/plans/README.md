# Overzicht

Plannen en toekomstvoorstellen voor [VSA-tooling](@bron). Ze staan op de documentatiesite
voor transparantie, maar zijn **niet normatief**.

Bij tegenstrijdigheid gelden [Specificaties](../specification/README.md) en
[Handleidingen](../manuals/index.md).

| Document                                                                                                                         | Onderwerp                                                                                                                                  |
| -------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| [mvsa-v0-syntax.md](mvsa-v0-syntax.md)                                                                                           | Werkplan/geschiedenis mvsa; draft-spec: [specification-mvsa](../specification-mvsa/README.md).                                             |
| [mvsa-conversions.md](mvsa-conversions.md)                                                                                       | Conversies mvsa ↔ mxl/mscz; normalisatie-diagonaal; doel-CLI per bronformaat. Hub: [Formaten & CLI](../formats/index.md).                  |
| [straat-clis.md](straat-clis.md)                                                                                                 | Straat-CLI’s / products / import; contracten via [contract-index](../formats/contract-index.md).                                           |
| [migratieplan-tooling-bibliotheek.md](migratieplan-tooling-bibliotheek.md)                                                       | **Voorstel:** één implementatie per functie; stappen 1–10 voor tooling ↔ bibliotheek (versheid, syllaben, export).                         |
| [adr-001-exportketen-en-catalogus.md](adr-001-exportketen-en-catalogus.md)                                                       | **Aangenomen (2026-11-24):** keuzes voor exportketen, publieke API, pin en catalogus-code (stap 3).                                        |
| [migratiematrix.md](migratiematrix.md)                                                                                           | **Inventaris:** per taak de canonieke plek in tooling, kopieën elders en het besluit.                                                      |
| [cursor-regels-voorstel.md](cursor-regels-voorstel.md)                                                                           | **Voorstel:** frontmatter, rechten en overlap in `.cursor` en `AGENTS.md` opschonen.                                                       |
| [ruff-rapport.md](ruff-rapport.md)                                                                                               | **Rapport:** eerste ruff-controle (stap 10); nog niets gerepareerd.                                                                        |
| [kerkslavisch-transliteratie.md](kerkslavisch-transliteratie.md)                                                                 | Bidirectionele hulptekst (ksl↔Latijn/Cyrillisch); blad lyric 2 vs Coria-dubbelpart; MVP-fases.                                             |
| [partituur-ir.md](partituur-ir.md)                                                                                               | Score-IR / partituur-IR: tussenmodel voor koormap-SVG + CoriB (contract + mini-voorbeeld).                                                 |
| [eigen-partituur-svg.md](eigen-partituur-svg.md)                                                                                 | Eigen SVG uit Score-IR (`mvsa svg --engine eigen`). Drie beelden plus transliteratie. Fase 4 besloten (doorgaan): de eigen SVG vervangt OSMD op het scherm. |
| [corib-mvp.md](corib-mvp.md)                                                                                                     | **CoriB MVP:** oefenspeler (mute/solo, cursor, tempo) op Score-IR + eigen SVG; mijlpalen M1–M4. Branch `corib`.                                 |
| [kale-muziek-svg-en-uitgaven.md](kale-muziek-svg-en-uitgaven.md)                                                                 | Afspraak: kale SVG (scherm vs blad), catalogus-PDF ≠ koormap-bouwsteen; later tall scherm / Score-IR.                                      |
| [translit-reviewcorpus.md](translit-reviewcorpus.md)                                                                             | Expert-review: woorden/zinnen ksl→Latijn en nl→Cyrillisch (mailbaar).                                                                      |
| [vsa-polyphony-proposal.md](vsa-polyphony-proposal.md)                                                                           | Alleen doorverwijzing; open restpunten in mvsa §10 / specification-mvsa.                                                                   |
| [uitgaveprofielen.md](https://github.com/orthodox-ronl/VSA-tooling/blob/focus-on-tooling/docs/plans/uitgaveprofielen.md)         | [Samenstelling](@bron) / uitgaveprofielen (alleen in git; veel interne repo-links).                                                        |
| [gebruikseisen-dragers.md](gebruikseisen-dragers.md)                                                                             | UX-eisen papier / tablet / telefoon.                                                                                                       |
| [docs-content-publiek-en-paginatypen.md](docs-content-publiek-en-paginatypen.md)                                                 | Pointer naar org-plan in bron (persona’s, paginatypen, werkplan).                                                                          |
| [specification-vsa-templates](../specification-vsa-templates/README.md)                                                          | Draft-spec melodietemplates (frasen, recite, SATB); later → `specification/`.                                                              |
| [specification-mvsa](../specification-mvsa/README.md)                                                                            | Draft-spec meerstemmige invoer (L + stemmen).                                                                                              |

TEv2 in docs: [TEv2 in tool-docs](../guides/tev2-docs.md).
