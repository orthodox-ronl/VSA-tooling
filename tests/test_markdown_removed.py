from pathlib import Path

import pytest

from vsa.markdown_mxl import RemovedDirectiveError, reject_removed_directives


def test_coria_directive_geeft_duidelijke_fout():
    with pytest.raises(RemovedDirectiveError, match="Coria is uitgefaseerd"):
        reject_removed_directives(':::coria "melodie.vsa":::\n', Path("x.md"))


def test_coria_in_codeblok_is_toegestaan():
    reject_removed_directives("```\n:::coria \"a.vsa\":::\n```\n", Path("x.md"))
