# Foutafhandeling

## Doel

Dit document beschrijft hoe VSA-implementaties fouten, waarschuwingen en [diagnostische meldingen](@) behoren te genereren en te rapporteren.

---

## Severity levels

[VSA](@) onderscheidt drie soorten [diagnostische meldingen](@):

* `error` — het document is ongeldig.
* `warning` — het document is geldig, maar bevat een mogelijk probleem.
* `info` — een informatieve melding zonder invloed op de geldigheid van het document.

---

## Foutcategorieën

[Diagnostische meldingen](@) worden onderverdeeld in de volgende categorieën:

* **syntax error** — de invoer voldoet niet aan de grammatica;
* **semantic error** — de invoer is syntactisch geldig, maar de betekenis is ongeldig;
* **validation error** — een normatieve validatieregel is geschonden;
* **rendering error** — het document kan niet correct worden gerenderd;
* **configuration error** — een configuratie- of omgevingsprobleem verhindert correcte verwerking.

---

## Diagnostiek

Het doel van diagnostiek is de gebruiker zoveel mogelijk bruikbare informatie te geven over problemen die tijdens de verwerking van een VSA-document worden aangetroffen.

Implementaties behoren daarom, waar redelijkerwijs mogelijk, de verwerking van een document voort te zetten nadat een fout is vastgesteld. Ook meldingen met [severity](@) `error` behoren niet automatisch te leiden tot onmiddellijke beëindiging van de verwerking. Hierdoor kunnen meerdere onafhankelijke fouten tijdens één verwerkingsronde worden gerapporteerd, zodat de auteur deze in één keer kan corrigeren.

Een implementatie mag de verwerking uitsluitend beëindigen wanneer verdere verwerking niet meer mogelijk is, bijvoorbeeld doordat de resterende documentstructuur niet meer betrouwbaar kan worden geïnterpreteerd of doordat geen zinvolle diagnostiek meer kan worden geproduceerd.

---

## Diagnostische meldingen

Standaard behoort iedere [diagnostische melding](@) minimaal de volgende informatie te bevatten:

* [severity](@);
* foutcode;
* foutcategorie;
* naam van het bronbestand;
* locatie in het bronbestand (regelnummer en positie);
* een korte beschrijving van het probleem;
* indien mogelijk een concrete suggestie voor herstel of een verwijzing naar documentatie die specifiek betrekking heeft op de betreffende foutcode.

---

## Fouten melden aan de beheerder

Deze regels gelden voor elk commando en script van VSA-tooling en van de
[bibliotheek](https://github.com/orthodox-ronl/bibliotheek). De **beheerder**
is degene die het commando draait; die hoeft het programma niet van binnen te
kennen.

| Regel | Eis                                                                                                                   |
| ----- | --------------------------------------------------------------------------------------------------------------------- |
| F1    | Eerste regel: `pad:regel:kolom: FOUTCODE`. Regel verplicht bij een fout in een tekstbestand; kolom als die bekend is. |
| F2    | Daaronder wat er mis is, kort, in gewone Nederlandse taal. Geen Engelse Python-melding als enige uitleg.              |
| F3    | Altijd een regel `Oplossing:` met een handeling die de beheerder kan uitvoeren.                                       |
| F4    | Waar zinvol een regel `Meer uitleg:` met een link naar een pagina op de site.                                         |
| F5    | Zonder `--verbose` compact, maar met F1 t/m F4. Met `--verbose` mag er meer bij (technische oorzaak, bronregel).      |
| F6    | Nooit een Python-traceback, behalve als de beheerder daar zelf om vraagt (`VSA_TRACE=1` of `BIEB_TRACE=1`).           |
| F7    | Elk startpunt heeft een vangnet op het hoogste niveau.                                                                |
| F8    | Ctrl+C geeft een korte melding "Afgebroken", exitcode 130, geen traceback.                                            |
| F9    | Ook een verkeerd commando of een verkeerde optie wordt in het Nederlands gemeld, met een oplossing.                   |
| F10   | Tests bewaken F6 t/m F9.                                                                                              |

**Pad (bij F1).** Het pad moet in de terminal aanklikbaar zijn en wordt dus
volledig afgedrukt, gerekend vanaf de werkmap. Op een terminal met kleur is
het voorste deel gedimd en valt het korte pad op: in
`content-source/catalogus/` het deel daarna, elders in `content-source/` het
deel daarna, en daarbuiten de bestandsnaam. In logbestanden en CI (of met
`NO_COLOR`) staan er geen kleurcodes.

Voorbeeld:

```text
content-source\input\_werk\voorbeeld.mvsa:7: VOORBEELD-CODE
  Dit bestand noemt een sjabloon, maar de oorspronkelijke VSA-tekst ontbreekt.
  Oplossing: verwijder regel 7 (template: ...), of zet de .vsa met dezelfde naam ernaast.
```

Bronfouten in `.vsa` blijven via `vsa validate` foutcode en bronregel tonen.

### Stand van de naleving (december 2026)

Deze regels worden **nog niet** overal nageleefd.

- `vsa.vangnet` voert F6 t/m F9 uit voor fouten die niemand anders opvangt
  (test: `tests/test_vangnet.py`). De commando's `vsa`, `mvsa`, `mxl`, `mscz` en
  `markdown` zijn erop aangesloten.
- `vsa.cli_messages` (`emit_cli_error` / `emit_cli_exception`) schrijft nu
  het blok `Oplossing:` (een oude `Hint:`-aanroep wordt omgezet). De losse
  `ERROR:`-regels in `products` en de `mvsa`-omzettingen lopen erdoorheen.
  Nog oud: het cataloguspad is nog ingekort (K1) en de diagnostiekweergave
  (`validation_display`, `ERROR:`/`Hint:` per diagnose).
- De scripts van de bibliotheek gebruiken `vsa.vangnet` (met terugval).
- `vsa validate` en de template-fouten tonen `pad:regel:kolom: CODE`, de uitleg,
  `Oplossing:` en `Meer uitleg:` (de diagnostiekweergave is dus niet meer oud).
  Nog oud: `mvsa validate` (`format_diagnostic`, één regel).

---

## Compacte uitvoer

Implementaties behoren een optie te bieden waarmee [diagnostische meldingen](@) in een compacte, machinevriendelijke vorm worden weergegeven.

In deze modus bevat iedere melding uitsluitend:

* foutcode;
* naam van het bronbestand;
* regelnummer;
* positie.

Deze uitvoervorm is bedoeld voor geautomatiseerde omgevingen, zoals CI/CD-pipelines en GitHub Actions, waar compacte, stabiele en eenvoudig verwerkbare diagnostiek de voorkeur heeft boven uitgebreide toelichtingen.

---

## Samenvattingen

Implementaties mogen na afloop van de verwerking een samenvatting van de aangetroffen [diagnostische meldingen](@) tonen.

Een samenvatting kan bijvoorbeeld het aantal `error`-, `warning`- en `info`-meldingen bevatten en is uitsluitend informatief.

---

## Compatibiliteit

Nieuwe foutcodes mogen in een MINOR-versie worden toegevoegd.

Bestaande foutcodes en hun betekenis mogen binnen dezelfde MAJOR-versie niet worden gewijzigd.

Foutcodes mogen uitsluitend worden verwijderd in een volgende MAJOR-versie.
