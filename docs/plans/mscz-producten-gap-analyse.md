# Gap-analyse: MSCZ-producten uit VSA-demo

Status: **analyse** (2026-12-14), niet normatief. Doel: vaststellen wat van de
vier VSA-demo-scripts

- `scripts/mscz-products.cmd`
- `scripts/sync_mscz_products.py`
- `scripts/export_mscz_coria_mxl.py` (1242 regels)
- `scripts/check_partituur_products.py`

(plus `partituur_product_meta.py`) al in VSA-tooling of de bibliotheek bestaat en wat
echt ontbreekt. Er is **geen code overgenomen**. De contracten staan in
[MSCZ-partituurcontract](../formats/mscz-partituur-contract.md) en
[MSCZ-producttransforms](../formats/mscz-product-transforms.md).

Peildatum: VSA-tooling `development` na PR #217; bibliotheek `main`;
VSA-demo laatste commit 2026-10-30.

## Samenvatting

- De **Coria-playbackketen** (`.mscz` → `.mxl`) is in VSA-tooling aanwezig als
  `export_mscz_to_playback_mxl` (`musicxml_playback_normalize.py`): MuseScore-export,
  SATB-explode, recite-explosie, timing, sanitize, accidentals.
- De **bibliotheek** heeft een eigen producten-pipeline (`products`, `product_regen`,
  `product_meta`, `coria_mxl`, `check_import_mvsa`) en bevat al 98 `.mscz`-bestanden
  (VSA-demo: 46).
- Wat **niet** is overgenomen: de VSA-demo-wrapper rond een basispartituur-`.mscz`
  (sibling-PDF + Coria-`.mxl` per bladermap), de **provenance-stamps in PDF/MXL** en de
  **freshness-gate** (`check_partituur_products`).

## Per onderdeel

| Onderdeel in VSA-demo | Plek nu | Oordeel |
| --- | --- | --- |
| MuseScore-export `.mscz` → `.mxl` (`musescore_export`, `find_musescore`) | `musescore_cli.convert_with_musescore`, `find_musescore` | aanwezig |
| SATB-explode naar S/A/T/B-parts (`satb_voice_map`, `explode_satb`, `make_score_part`) | `musicxml_satb_layout.ensure_playback_musicxml` | aanwezig, andere implementatie |
| Recite-explosie (`expand_recite_notes` en hulpfuncties) | `musicxml_recite_expand` | aanwezig (port) |
| Pauzemaat, cesuur-rust, leidende rusten, senza-misura, tempo | `musicxml_coria_timing` | aanwezig (port) |
| Playback-accidentals, Coria-sanitize | `musicxml_coria_timing`; ook `bibliotheek/scripts/coria_mxl.py` | aanwezig, op twee plekken |
| Coria-checklist (`coria_importer_violations`) | `musicxml_playback_checklist` | aanwezig |
| `.mxl` zonder DOCTYPE schrijven (`write_mxl`) | `musicxml_package.write_musicxml_output` | aanwezig |
| Melisma-extenders, lyrics van sopraan kopiëren (`apply_melisma_extenders`, `copy_lyrics_from_soprano`) | niet gevonden onder deze namen | **te controleren** |
| Layout-markup strippen (`strip_layout`) | deels in `musicxml_coria_timing.sanitize_coria_importer` | **te controleren** |
| `.mscz`-normalisatie (`apply_mscz_layout`) | `mscz_layout`, `mscz_partituur`; script ook in bibliotheek | aanwezig |
| Bestandsnaamregels (`score_filenames`: geen spaties, `.print.mscz`) | `scripts/score_filenames.py` | aanwezig |
| Provenance in PDF/MXL (`partituur_product_meta`: `vsa-partituur-sha256`, `vsa-generated-at`, `vsa-generator`) | alleen voor `.mvsa`-import (`mvsa_partituur_stamp`) en in bibliotheek `product_meta` | **ontbreekt** voor `.mscz`-producten |
| Wrapper: sibling-PDF + Coria-`.mxl` per basispartituur (`sync_mscz_products`, `mscz-products.cmd`) | `products` (bibliotheek) werkt vanuit `.mvsa`/`.vsa`; `.mscz`-spoor niet gevonden | **ontbreekt of vervangen** |
| Freshness-gate op partituur-hash (`check_partituur_products`) | `products_meta.freshness` (sidecar-JSON, geen embedded stamp) | **ander mechanisme** |

## Verschil in aanpak

VSA-demo bewaart de hash **in het productbestand** (MXL `miscellaneous-field`, PDF
Info-dict). VSA-tooling en de bibliotheek bewaren die in een **sidecar**
(`*.products-meta.json`, zie [products-meta](../formats/products-meta.md)). Een 1-op-1
overname zou dus een tweede, concurrerend mechanisme toevoegen.

## Niet geverifieerd

- Of de bibliotheek nog een `.mscz`-wrapper nodig heeft, of dat `.mscz` daar alleen
  invoer is voor `mscz mvsa` en verder niet als basis voor PDF/Coria dient.
- Of de twee "te controleren"-regels (melisma-extenders, layout-strip) een echt gat zijn:
  dat vergt een vergelijking van uitvoer op echte `.mscz`-bestanden met MuseScore, wat in
  de cloud-omgeving niet kan.
- De werking van de VSA-demo-scripts zelf is niet uitgevoerd.

## Voorstel volgende stap (alleen na akkoord)

1. Op een lokale machine met MuseScore dezelfde `.mscz` door
   `export_mscz_coria_mxl.py` (VSA-demo) en `vsa mscz mxl` halen en de `.mxl` vergelijken;
   verschillen bepalen of er echt iets te porten is.
2. Pas daarna beslissen over embedded stamps en over een `.mscz`-wrapper.
