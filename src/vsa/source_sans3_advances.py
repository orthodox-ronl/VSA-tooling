"""Source Sans 3 advance-width table loader (weight 400).

Loads versioned font metrics from `source_sans3_advances.json`.
"""

from __future__ import annotations

import json
from pathlib import Path

_TABLE_PATH = Path(__file__).with_name("source_sans3_advances.json")
_TABLE = json.loads(_TABLE_PATH.read_text(encoding="utf-8"))

SOURCE_SANS3_UNITS_PER_EM = int(_TABLE["units_per_em"])
SOURCE_SANS3_DEFAULT_ADVANCE = int(_TABLE["default_advance"])
SOURCE_SANS3_ADVANCES = {
    int(codepoint): int(advance)
    for codepoint, advance in dict(_TABLE["advances"]).items()
}
