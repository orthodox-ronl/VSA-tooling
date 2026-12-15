# Ruff: eerste rapport (2026-12-06)

Status: **afgerond** (de meldingen zijn opgeruimd en `ruff check` draait in CI).

Migratieplan stap 10. Bijgewerkt 2026-12-06: de meldingen in tooling zijn opgeruimd en
`scripts/check.cmd` (dus ook CI) draait nu `ruff check src tests`.

Instelling: `[tool.ruff]` in `pyproject.toml` (regels E4, E7, E9, F; ruff 0.17).
De standaardregels van ruff 0.17 zelf zijn veel breder (549 meldingen in
tooling); daarom is de keuze vastgelegd.

## Uitkomst

| Code | Betekenis                          | tooling | bibliotheek `scripts` | Automatisch te herstellen |
| ---- | ---------------------------------- | ------- | --------------------- | ------------------------- |
| F401 | import niet gebruikt               | 27      | 29                    | ja                        |
| E402 | import niet bovenaan               | 1       | 14                    | nee                       |
| F841 | variabele niet gebruikt            | 6       | 1                     | nee                       |
| E741 | verwarrende naam (bijv. `l`)       | 5       | 1                     | nee                       |
| F541 | f-string zonder invulplek          | 4       | 1                     | ja                        |
| E731 | lambda toegekend aan een naam      | 1       | 1                     | nee                       |
| F811 | naam twee keer gedefinieerd        | 1       | 1                     | ja                        |
|      | **totaal**                         | **45**  | **48**                |                           |

Geen onbekende namen of syntaxisfouten (F821, E9).

## Aandachtspunten

- Sommige F401 zijn bewust: een module biedt een naam opnieuw aan. Niet blind
  `ruff check --fix` draaien; zulke regels krijgen eerst `# noqa: F401`.
- Een bredere controle (regel B023, functie in een lus) meldt plaatsen in
  `eigen_svg.py`, `musicxml_playback_checklist.py` en in bibliotheek
  `mscz_content_cleanup.py` en `staff_clefs.py`. Niet beoordeeld; dit kunnen
  echte fouten zijn of niet.
- F841 `changed_any` in `syllable_dict_check.py` is het nakijken waard.

## Voorstel voor later

1. ~~De meldingen in tooling opruimen~~ (gedaan).
2. ~~`ruff check` als stap in CI~~ (gedaan, in `scripts/check.cmd`).
3. Dan hetzelfde in bibliotheek.

## Opnieuw draaien

```cmd
cd /d C:\Git\orthodox-ronl\VSA-tooling
python -m pip install ruff
python -m ruff check src tests scripts --statistics
```
