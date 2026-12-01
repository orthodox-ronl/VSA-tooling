from docs_contracts import read_doc, assert_terms


def test_multiple_height_marker_contract_is_in_current_specs():
    text = read_doc("syntax_spec") + read_doc("rendering_spec")

    assert_terms(
        text,
        (
            "[<EHM>:]",
            '":]" ;',
            "mogen meerdere hoogte-markeringen voorkomen",
            "eerste hoogte-markering = beginhoogte",
            "latere hoogte-markering = lokale hoogte op die positie",
        ),
    )
