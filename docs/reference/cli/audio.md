# `vsa audio` — exporteren naar audio (preview)

Exporteer playback-MusicXML (of ``.vsa`` / ``.mvsa`` / ``.mscz``) naar een
afspeelbaar audiobestand (``.mp3`` standaard) via MuseScore. Alleen het
**artefact** — geen speler en geen stemkeuze. De consumer-site maakt de
afspeelknop.

## Synopsis

```text
vsa audio [-h] [--config CONFIG] [--format {mp3,ogg,wav}]
          [--musescore PATH] [--section SECTION] [--keep-mxl PATH]
          input output
```

Voor ``.mvsa``-workflows: [`mvsa mp3` / `ogg` / `wav`](mvsa.md#mvsa-mp3)
(``path`` + ``-o``; het subcommando is het formaat).

**Invoer:** `input` mag één bronbestand **of** een map zijn (recursief). Bij
meerdere bronnen is `output` een **uitvoermap**; bestandsnamen volgen
``<bronnaam>.<formaat>`` (bijv. ``lied.mvsa.mp3``). ``--keep-mxl`` alleen bij
precies één bron. Zie [Invoer bestand of map](input-pad.md).

## Beschrijving

`vsa audio` leest `input` en schrijft `output`:

| `input`-type              | Gedrag                                                                 |
| ------------------------- | ---------------------------------------------------------------------- |
| ``.mxl`` / ``.musicxml``  | Direct MuseScore → audio                                               |
| ``.vsa``                  | Eerst playback-MusicXML (zelfde pad als products-MXL: bron-deling, geen stille syllabify + opschonen (finalize); zie [syllabificatie](../../formats/syllabificatie.md)), dan de eigen audio-generator (of `--engine musescore`) → audio |
| ``.mvsa``                 | Eerst playback-MusicXML (vier parts), dan MuseScore → audio            |
| ``.mscz``                 | Fallback: MuseScore → ``.mxl``, dan → audio                            |
| map                       | Alle passende bestanden eronder; ``output`` = uitvoermap               |

Zonder expliciete extensie op `output` geldt ``--format`` (default ``mp3``,
of ``[audio].format`` in ``vsa.toml``).

Vereist **MuseScore 4** (of 3), zoals `mvsa pdf` / `mvsa mscz`, én
**ffmpeg** op PATH (knippt sleepstilte aan het eind; checklist A5 in
[formats/audio](../../formats/audio.md)).

## Argumenten en opties

| Naam                       | Verplicht | Betekenis                                                                        | Default                          |
| -------------------------- | --------- | -------------------------------------------------------------------------------- | -------------------------------- |
| `input`                    | Ja        | Bronbestand of map (``.mxl`` / ``.musicxml`` / ``.vsa`` / ``.mvsa`` / ``.mscz``) | —                                |
| `output`                   | Ja        | Doelbestand (``.mp3`` / ``.ogg`` / ``.wav``), of uitvoermap bij meerdere bronnen | —                                |
| `--format {mp3,ogg,wav}`   | Nee       | Formaat als `output` geen audio-extensie heeft                                   | ``mp3`` of ``[audio].format``    |
| `--musescore PATH`         | Nee       | Pad naar MuseScore-executable                                                    | Auto-detectie                    |
| `--section SECTION`        | Nee       | Alleen bij ``.mvsa``: deze ``@sectie``-id (niet ``@blok``)                       | Hele bestand                     |
| `--engine {musescore,eigen}` | Nee     | Waarmee de noten klinken: MuseScore, of de [eigen generator](#eigen-generator)  | ``eigen``                        |
| `--klanken MAP`            | Nee       | Bij `--engine eigen`: map met samples (`salamander-grand-piano/<nootnummer>.mp3`) | `VSA_KLANKEN_DIR`; anders reserve-klank (met melding). Een opgegeven map zonder `salamander-grand-piano` geeft een fout |
| `--keep-mxl PATH`          | Nee       | Bewaar tussenliggende playback-``.mxl`` (alleen bij één bron)                    | — (tijdelijk bestand)            |
| `--config CONFIG`          | Nee       | Pad naar ``vsa.toml``                                                            | Auto-detectie                    |
| `-h`, `--help`             | Nee       | Toon hulp                                                                        | —                                |

## Eigen generator

De eigen generator is de default; MuseScore is **niet** nodig (`--engine musescore` voor de oude route). De generator
(`src/vsa/audio_synth.py`) leest de noten uit de playback-MusicXML, rekent
posities met de tempo-aanwijzingen (`<sound tempo>`) om naar seconden,
voegt gebonden noten samen, laat sierlijke noten en rusten buiten beschouwing
en mixt alle partijen met één instrument per MIDI-programma. Nu klinkt alles
als piano: uit de samples in `--klanken` (pitch-shift naar de gevraagde toon),
of zonder samples uit een ingebouwde reserve-klank. Het niveau is piek
-12 dBFS, gelijk aan de bestaande MuseScore-mp3's. Daarna knippen en
coderen zoals altijd (A5).

Eenvoudige herhalingstekens (`repeat forward/backward`) worden twee keer
gespeeld; volta's (`ending`), segno, coda en dergelijke geven een duidelijke
foutmelding in plaats van verkeerde audio. Niet in v1: dynamiek, pedaal,
andere instrumenten dan piano.

## Output

- **stdout**: `Audio geschreven naar: <pad>` (en optioneel `MXL: …`)
- **bestand**: het audiobestand op `output`

## Exit status

| Exitcode | Betekenis                                      |
| -------- | ---------------------------------------------- |
| `0`      | Succes                                         |
| `1`      | Bron ontbreekt, MuseScore ontbreekt, of fout   |

## Voorbeelden

```cmd
cd /d C:\Git\orthodox-ronl\VSA-tooling
vsa audio examples\docs-walkthroughs\oefenmelodie\oefenmelodie.vsa generated\oefenmelodie.mp3
vsa audio generated\lied.mxl generated\lied.mp3
vsa audio generated\lied.mxl generated\lied --format ogg
```

## Zie ook

- [Invoer bestand of map](input-pad.md)
- [Formaat `.mp3` / audio](../../formats/audio.md)
- [`mvsa mp3` / `ogg` / `wav`](mvsa.md#mvsa-mp3)
- [`vsa score-ir --musicxml`](products.md) (playback-``.mxl``)
