from docs_contracts import ARCHITECTURE, SPECIFICATION, read, assert_terms


DIRECTIVE_DOCS = (
    SPECIFICATION / "directives.md",
    ARCHITECTURE / "directives.md",
)


def test_current_directive_docs_define_bracket_dispatch_contract():
    text = "\n".join(read(path) for path in DIRECTIVE_DOCS)

    assert_terms(
        text,
        (
            "bracket-token ::=",
            'height-marker ::= "[" [ EHM ] ":]"',
            'pitch-transition ::= "[" [ EHM ] ":" EHM "]"',
            "Bracket-directives zijn tokens tussen `[` en `]`",
            "De parser moet eerst bepalen welk type bracket-token is aangetroffen",
        ),
    )
