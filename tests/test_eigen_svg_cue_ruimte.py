"""O7b: de breedte voor een @tekst volgt na de verdeling over de systemen.

Een @tekst (cue) mag doorlopen in de volgende maten zonder eigen @tekst (O7a).
De eigen maat hoeft dus niet de hele tekst te herbergen.
"""

from __future__ import annotations

from vsa import eigen_svg_maten as maten
from vsa.eigen_svg import _fifths
from vsa.eigen_svg_maten import MEASURE_GLUE, _measure_end, _met_cue_ruimte, _systems
from vsa.eigen_svg_tekst import _cue_lines
from vsa.score_ir import export_mvsa_to_score_ir

MVSA = '---\ntitel: Zonder titel\ntaal: nl\nzoektekst: |-\n  Barmhartigheid, vrede, een offer, een offer van lof\n  en met uw geest\n  Wij hebben ze bij de Heer\n  Het is waardig en recht U te aanbidden de Vader en de Zoon, en de Heilige Geest, de Eenwezenlijke en Ondeelbare Drievuldigheid\n  Heilig, heilig, heilig de Heer Sabaoth, vol zijn hemel en aarde van Uw heerlijkheid Hosanna, hosanna in den hoge Gezegendis Hij, die komt in de Naam des Heren Hosannain den hoge\n  Amen,\n  amen\n  U bezingen wij, U zegenen wij, U danken wij, o Heer en wij bidden U, en wij bidden U onze God, onze God, onze God\ndo: G4\nmode: major\ntempo: 131\n---\n\n@title "Zonder titel"\n@do G4\n@mode major\n@tempo 131\n@oct S=0 A=-1 T=-1 B=-2\n\n@sectie s1\n@tekst "P: Laat ons eerbiedig staan ... om het heilig Offer in vrede op te dragen"\n#maat 1\nL: Barm | -har~&~-tig-heid, | vre~&~ -de, een | of_-fer, een | of.&.&. &. &~ &~  |\nS: f#-  | /   &\\  /   /     | /   &/2 \\   \\   | \\   -    -   | /  &\\&\\ &\\ &/ &/2 |b\nA: d#   | /   &#\\ /   /     | /   &/2 \\   \\   | \\   -    -   | /  &\\&\\ &#\\&/ &/2 |g+\nT: b    | -   &-  -   /2    | -   &-  -   -   | -   -    -   | -  &-&\\2&- &- &-  |b\nB: b    | /3  &\\3 /3  \\     | /3  &-  \\   /   | \\3  -    -   | -  &-&/ &\\3&/3&-  |e\n\n#maat 6\nL: ().&.&. &.-fer van | lof__ ||\nS: c  &\\&\\ &\\ \\   -   | /     ||g\nA: a+ &\\&\\ &\\ #\\  -   | /     ||e\nT: a  &/&/ &\\ -   -   | -     ||b\nB: e  &-&#\\&/ \\3  -   | /3    ||e\n\n'


def _doc():
    return export_mvsa_to_score_ir(MVSA)


def test_maat_met_tekst_wordt_niet_breder_dan_de_noten_nodig_hebben():
    doc = _doc()
    fifths = _fifths(doc)
    m1 = doc["measures"][0]
    assert _cue_lines(m1)
    oud = _measure_end(m1, 0.0, fifths=fifths)[3]
    groep = list(enumerate(doc["measures"][:4]))
    nieuw_m1 = _met_cue_ruimte(groep, fifths=fifths, vsa_width=0.0)[0][1]
    assert nieuw_m1["_cue_min"] == 0.0, "de volgende maten zonder tekst bieden genoeg ruimte"
    assert _measure_end(nieuw_m1, 0.0, fifths=fifths)[3] < oud / 2


def test_maat_met_tekst_aan_het_eind_van_het_systeem_houdt_ruimte_voor_de_tekst():
    doc = _doc()
    fifths = _fifths(doc)
    alleen = list(enumerate(doc["measures"][:1]))
    m = _met_cue_ruimte(alleen, fifths=fifths, vsa_width=0.0)[0][1]
    assert m["_cue_min"] > 100.0, "geen maten erna: de tekst moet in de eigen maat passen"


def test_systeemverdeling_gebruikt_de_vrijgekomen_ruimte():
    doc = _doc()
    fifths = _fifths(doc)
    maten_lijst = list(doc["measures"])
    nieuw = _systems(maten_lijst, system_width=1270.0, show_music=True, fifths=fifths, vsa_width=0.0)
    voorbereid = maten._system_preamble(36.0, fifths=fifths)[0]
    oud = maten._verdeel_segment(
        list(enumerate(maten_lijst)),
        1270.0 - voorbereid,
        voorbereid,
        maten._system_key_ref(36.0, fifths=fifths),
        fifths,
        0.0,
    )
    assert len(nieuw[0]) > len(oud[0]), "voorheen bleven er maar 2 maten in het eerste systeem"
    assert len(nieuw) <= len(oud)


def test_tekst_past_altijd_in_het_systeem():
    """Elke @tekst past (ook als twee regels) tot het eind van de maten waarover hij mag lopen."""
    doc = _doc()
    fifths = _fifths(doc)
    groepen = _systems(
        list(doc["measures"]), system_width=1270.0, show_music=True, fifths=_fifths(doc), vsa_width=0.0
    )
    for groep in groepen:
        ms = _met_cue_ruimte(groep, fifths=fifths, vsa_width=0.0)
        totaal = sum(_measure_end(m, 0.0, fifths=fifths)[3] + MEASURE_GLUE for _i, m in ms)
        assert totaal <= 1270.0 + 1e-6 or len(groep) == 1
    assert maten.MEASURE_GLUE == MEASURE_GLUE
