"""Align mvsa LSATB columns (canonical L↔SATB layout).

See docs/specification-mvsa/syntax.md.
"""

from __future__ import annotations

import sys

from .mvsa_marks import lookup_mark
from .mvsa_parse import (
    LPosition,
    _ELMS,
    _attach_lyric_punct,
    _consume_known_mark,
    _is_syllable_char,
    _is_woordstreepje,
    _read_elms,
    escape_lyric_periods_for_mvsa,
    parse_l_positions,
    split_tuplet_braces,
    split_voice_measure_tokens,
)
from .mvsa_validate import is_lyrics_stem, parse_regelidentifier, _split_bars


def _extend_span_trailing_after_marks(s: str, i: int) -> int:
    """Neem whitespace + ``attach=after``-marks mee in de L-token-span.

    Stopt vóór ``attach=before`` (die hoort bij de volgende positie). Zelfde
    mark-semantiek als ``parse_l_positions`` / ``_append_trailing_marks``.
    """
    n = len(s)
    while True:
        j = i
        while j < n and s[j].isspace():
            j += 1
        mark, k, consumed = _consume_known_mark(s, j)
        if not consumed or mark is None:
            break
        spec = lookup_mark(mark.raw)
        if spec is None or spec.attach != "after":
            break
        i = k
    return i


def _consume_leading_before_marks(s: str, i: int) -> int:
    """Sla ``attach=before``-marks (+ whitespace erna) over; index ná de marks."""
    n = len(s)
    while True:
        mark, j, consumed = _consume_known_mark(s, i)
        if not consumed or mark is None:
            break
        spec = lookup_mark(mark.raw)
        if spec is None or spec.attach != "before":
            break
        i = j
        while i < n and s[i].isspace():
            i += 1
    return i


def _l_token_lyric_offset(token: str) -> int:
    """Kolom van de zingtekst binnen een L-token (ná leading before-marks)."""
    return _consume_leading_before_marks(token, 0)


def _l_position_spans(measure: str) -> list[tuple[int, int]]:
    """Return (start, end) spans for each L-position within ``measure``.

    Spans bevatten ook plakkende ``[…]``-marks (before vóór de lyric, after
    erna), zodat align/syllabify die structurele tokens niet weggooien.
    """
    s = measure
    stripped = s.strip()
    if not stripped:
        return []
    offset = len(s) - len(s.lstrip()) if s.strip() else 0
    # Prefer left index of stripped content
    offset = s.find(stripped[0]) if stripped else 0
    positions = parse_l_positions(stripped)
    spans: list[tuple[int, int]] = []
    i = 0
    n = len(stripped)
    pi = 0
    while i < n and pi < len(positions):
        if stripped[i].isspace():
            i += 1
            continue
        if stripped[i] in ",;:!?":
            i += 1
            continue
        if stripped[i] == ".":
            is_elm_dot = any(
                stripped.startswith(e, i) and e in (".", "..", "_.", "-.", "~.")
                for e in _ELMS
            )
            if not is_elm_dot:
                i += 1
                continue
        # Stray woordstreepje vóór '(' of andere non-letter: zelfde als
        # parse_l_positions. Anders wordt ``mach_-(ti`` / ``)-(de)`` een
        # wees-token ``-`` en verdwijnt de laatste lettergreep bij align (T5 /
        # MVSA-SYNC).
        if _is_woordstreepje(stripped[i]) and not (
            i + 1 < n and _is_syllable_char(stripped[i + 1])
        ):
            i += 1
            continue

        mark, j, consumed = _consume_known_mark(stripped, i)
        if consumed:
            if mark is not None:
                spec = lookup_mark(mark.raw)
                if spec is not None and spec.attach == "after":
                    # Wees-after-mark (hoort bij vorige positie); skip.
                    i = j
                    continue
                if spec is None or spec.attach != "before":
                    i = j
                    continue
            else:
                # Onbekende/unclosed bracket — zelfde skip als parse.
                i = j
                continue
            # before-mark(s): start van deze positie
            start = i
            i = _consume_leading_before_marks(stripped, i)
        else:
            start = i

        if i >= n:
            break
        if stripped[i] == "(":
            close = stripped.find(")", i + 1)
            if close < 0:
                close = n - 1
            i = close + 1
            _, i = _read_elms(stripped, i, allow_bare_dash=False)
            _, i = _attach_lyric_punct(stripped, i, "")
            i = _extend_span_trailing_after_marks(stripped, i)
            spans.append((start + offset, i + offset))
            pi += 1
            continue
        if _is_woordstreepje(stripped[i]) and i + 1 < n and _is_syllable_char(stripped[i + 1]):
            i += 1
        while True:
            while i < n and (
                _is_syllable_char(stripped[i]) or stripped[i] in "'’ʹ"
            ):
                i += 1
            _, i = _attach_lyric_punct(stripped, i, "")
            _, i = _read_elms(stripped, i)
            _, i = _attach_lyric_punct(stripped, i, "")
            if (
                i < n
                and _is_woordstreepje(stripped[i])
                and i + 1 < n
                and _is_syllable_char(stripped[i + 1])
            ):
                break
            break
        i = _extend_span_trailing_after_marks(stripped, i)
        spans.append((start + offset, i + offset))
        pi += 1
    return spans


def _format_lpos_with_marks(p: LPosition) -> str:
    """``_format_lpos`` plus plakkende ``[…]``-marks (before/after)."""
    before = "".join(f"[{m.raw}]" for m in p.marks_before)
    after = "".join(f"[{m.raw}]" for m in p.marks_after)
    return f"{before}{_format_lpos(p)}{after}"


def _l_tokens(measure: str) -> list[str]:
    braced = _l_tokens_with_tuplets(measure)
    if braced is not None:
        return braced
    spans = _l_position_spans(measure)
    if spans:
        return [measure[a:b] for a, b in spans]
    return [_format_lpos_with_marks(p) for p in parse_l_positions(measure)]


def _l_tokens_with_tuplets(measure: str) -> list[str] | None:
    """L-tokens als de maat een triool ``3{…}`` bevat, anders ``None``.

    De accolades gaan er eerst uit (zodat alle tellers gewoon werken) en
    komen daarna terug op de eerste en laatste positie van de groep:
    ``3{`` vóór het eerste token, ``}`` achter het laatste.
    """
    if "{" not in measure and "}" not in measure:
        return None
    stripped, groups, errors = split_tuplet_braces(measure)
    if errors or not groups:
        return None
    positions = parse_l_positions(measure)
    tokens = _l_tokens(stripped)
    if len(tokens) != len(positions):
        return None
    for k, p in enumerate(positions):
        if p.tuplet_start:
            tok = tokens[k]
            # Woordstreepje blijft vooraan: ``Al-3{hei~``, niet ``Al 3{-hei~``.
            cut = 1 if tok[:1] in ("-", "=") and p.continues_word else 0
            tokens[k] = tok[:cut] + f"{p.tuplet}{{" + tok[cut:]
        if p.tuplet_end:
            tokens[k] = tokens[k] + "}"
    return tokens


def _format_lpos(p: LPosition) -> str:
    def _syl(s: str) -> str:
        return escape_lyric_periods_for_mvsa(s)

    if p.recite:
        parts: list[str] = []
        for i, syl in enumerate(p.syllables):
            if i:
                if i - 1 < len(p.links) and p.links[i - 1]:
                    hard = i - 1 < len(p.hard_links) and p.hard_links[i - 1]
                    parts.append("=" if hard else "-")
                else:
                    parts.append(" ")
            parts.append(_syl(syl))
        lead = ("=" if p.continues_word_hard else "-") if p.continues_word else ""
        return "(" + lead + "".join(parts) + ")" + _format_elms(p.elms)
    if p.continues_word:
        prefix = "=" if p.continues_word_hard else "-"
    else:
        prefix = ""
    if not p.syllables:
        return prefix + _format_elms(p.elms)
    # Zinspunt ná ELM: ``schaamd_.`` ≠ gestipte half → ``schaamd_\\.``.
    core0, dots0 = _split_trailing_periods(p.syllables[0])
    body = _syl(core0) if dots0 else _syl(p.syllables[0])
    trailing_dots = dots0
    for i, syl in enumerate(p.syllables[1:]):
        link = p.links[i] if i < len(p.links) else True
        core, dots = _split_trailing_periods(syl)
        piece = _syl(core) if dots else _syl(syl)
        if link:
            hard = i < len(p.hard_links) and p.hard_links[i]
            body += ("=" if hard else "-") + piece
        else:
            body += " " + piece
        trailing_dots = dots
    return prefix + body + _format_elms(p.elms) + trailing_dots


def _split_trailing_periods(syll: str) -> tuple[str, str]:
    n = 0
    while n < len(syll) and syll[-(n + 1)] == ".":
        n += 1
    if n == 0:
        return syll, ""
    return syll[:-n], "\\." * n


def _format_elms(elms: list[str]) -> str:
    """Join melisma ELM slots with ``&`` (``_&-&_``), not concatenated."""
    if not elms:
        return ""
    return "&".join(elms)


def _voice_tokens(measure: str) -> list[str]:
    """Stem tokens; compact ``&``-padding so slot-align starts clean."""
    out: list[str] = []
    for raw in split_voice_measure_tokens(measure):
        compact = "&".join(p.strip() for p in raw.split("&"))
        if compact:
            out.append(compact)
    return out


def _place_at_anchors(tokens: list[str], anchors: list[int]) -> str:
    if not tokens:
        return ""
    width = max(a + len(t) for a, t in zip(anchors, tokens))
    buf = [" "] * width
    for a, t in zip(anchors, tokens):
        for j, ch in enumerate(t):
            buf[a + j] = ch
    return "".join(buf).rstrip()


def _pad_ampersand_slots(parts: list[str], widths: list[int]) -> str:
    """Left-align each ``&``-slot in ``widths`` so ``&`` columns line up."""
    if len(parts) <= 1:
        return parts[0] if parts else ""
    out: list[str] = []
    for i, part in enumerate(parts):
        if i < len(parts) - 1:
            out.append(part.ljust(widths[i]))
        else:
            out.append(part)
    return "&".join(out)


def _align_ampersands_in_position(
    l_tok: str, voice_toks: list[str]
) -> tuple[str, list[str]]:
    """Pad L and stem tokens so each ``&`` shares a column (when L has ``&``).

    Leading woordstreepje ``-`` op L (``-neer_&_``) hoort bij de lijm tussen
    posities, niet bij de slotbreedte vóór ``&`` — anders schuift de stem-``&``
    één kolom te ver t.o.v. de L-``&`` na het terugplaatsen van die ``-``.
    """
    if "&" not in l_tok:
        return l_tok, voice_toks
    prefix = ""
    core = l_tok
    if core.startswith("-"):
        prefix = "-"
        core = core[1:]
    if "&" not in core:
        return l_tok, voice_toks
    l_parts = core.split("&")
    v_parts_rows = [vt.split("&") for vt in voice_toks]
    n_slots = len(l_parts)
    for row in v_parts_rows:
        if len(row) != n_slots:
            # Slot-telling verschilt: geen &-pad (validate vangt SYNC).
            return l_tok, voice_toks
    widths = [len(l_parts[i]) for i in range(n_slots)]
    for row in v_parts_rows:
        for i, part in enumerate(row):
            if len(part) > widths[i]:
                widths[i] = len(part)
    # Laatste slot: geen trailing pad nodig voor &-align.
    new_l = prefix + _pad_ampersand_slots(l_parts, widths)
    new_v = [_pad_ampersand_slots(row, widths) for row in v_parts_rows]
    return new_l, new_v


def _build_aligned_measure(
    l_tokens: list[str], voice_rows: list[list[str]]
) -> tuple[str, list[str]]:
    """Align voice pitch starts under L position starts (first letter / '(').

    Word-joining '-' stays on the syllable (``le-lu`` or ``le -lu`` when a
    stem-token needs an extra column so voice tokens stay space-separated).
    Extra width for long stem-tokens is absorbed in gaps, never by turning
    the joining '-' into an ELM (no ``le-  lu``).

    When an L-token contains ``&``, each ``&`` is aligned under the matching
    ``&`` on S/A/T/B (padding slots with spaces; see syntax.md).
    """
    n = len(l_tokens)
    if n == 0:
        return "", ["" for _ in voice_rows]
    for row in voice_rows:
        if len(row) != n:
            raise ValueError(f"positietelling L={n} vs stem={len(row)}")

    # Eerst &-slots binnen posities uitlijnen (kan L en stemtokens verbreden).
    padded_l: list[str] = []
    padded_voices: list[list[str]] = [list(row) for row in voice_rows]
    for i in range(n):
        v_at_i = [row[i] for row in padded_voices]
        new_l, new_v = _align_ampersands_in_position(l_tokens[i], v_at_i)
        padded_l.append(new_l)
        for ri, vt in enumerate(new_v):
            padded_voices[ri][i] = vt

    contents: list[str] = []
    glues: list[str] = []
    for i, raw in enumerate(padded_l):
        if i == 0:
            glues.append("")
            contents.append(raw)
        elif raw.startswith("-"):
            glues.append("-")
            contents.append(raw[1:])
        else:
            glues.append(" ")
            contents.append(raw)

    if padded_voices:
        voice_w = [
            max(len(row[i]) for row in padded_voices) for i in range(n)
        ]
    else:
        voice_w = [len(contents[i]) for i in range(n)]

    starts = [0] * n
    for i in range(1, n):
        # Always leave ≥1 free column after the previous stem-token so
        # whitespace still separates voice tokens on re-parse.
        voice_need = starts[i - 1] + voice_w[i - 1] + 1
        if glues[i] == "-":
            tight = starts[i - 1] + len(contents[i - 1]) + 1
            starts[i] = max(tight, voice_need)
        else:
            prev_span = max(len(contents[i - 1]), voice_w[i - 1])
            starts[i] = max(starts[i - 1] + prev_span + 1, voice_need)

    parts: list[str] = []
    col = 0
    out_anchors: list[int] = []
    for i in range(n):
        if i > 0:
            if glues[i] == "-":
                # Place '-' immediately before the syllable (anker = first letter).
                # Extra room becomes spaces *before* the hyphen: ``le -lu``, not
                # ``le-  lu`` (the latter makes '-' an ELM).
                hyphen_at = starts[i] - 1
                if hyphen_at < col:
                    hyphen_at = col
                    starts[i] = hyphen_at + 1
                if col < hyphen_at:
                    parts.append(" " * (hyphen_at - col))
                    col = hyphen_at
                parts.append("-")
                col += 1
            else:
                need = starts[i] - col
                if need < 1:
                    need = 1
                parts.append(" " * need)
                col += need
        if col < starts[i]:
            parts.append(" " * (starts[i] - col))
            col = starts[i]
        # Stem onder de zingtekst, niet onder leading ``[cresc]`` e.d.
        out_anchors.append(col + _l_token_lyric_offset(contents[i]))
        parts.append(contents[i])
        col += len(contents[i])

    l_out = "".join(parts).rstrip()
    voice_out = [_place_at_anchors(row, out_anchors) for row in padded_voices]
    return l_out, voice_out


def _align_system_contents(contents: dict[str, str], order: list[str]) -> dict[str, str]:
    splits = {m: _split_bars(contents[m]) for m in order}
    n_seg = len(splits[order[0]].segments)
    for m in order[1:]:
        if len(splits[m].segments) != n_seg:
            raise ValueError(
                f"maat-telling verschilt: {order[0]}={n_seg} vs {m}={len(splits[m].segments)}"
            )

    l_marker = next(m for m in order if is_lyrics_stem(m))
    ref_bars = splits[l_marker].bar_tokens
    ref_leading = splits[l_marker].leading_bar
    for m in order:
        if splits[m].bar_tokens != ref_bars:
            raise ValueError(
                f"maatstrepen verschillen: {l_marker}={ref_bars} vs {m}={splits[m].bar_tokens}"
            )
        if splits[m].leading_bar != ref_leading:
            raise ValueError(
                f"leidende maatstreep verschilt: {l_marker}={ref_leading!r} "
                f"vs {m}={splits[m].leading_bar!r}"
            )

    # Preserve stem eindankers; L should have none.
    anchors_by_marker = {
        m: list(splits[m].bar_anchors) for m in order
    }

    out_segs: dict[str, list[str]] = {m: [] for m in order}

    for si in range(n_seg):
        l_toks = _l_tokens(splits[l_marker].segments[si])
        voice_order = [m for m in order if m != l_marker]
        voice_rows = [_voice_tokens(splits[m].segments[si]) for m in voice_order]
        extra_l = [m for m in order if m != l_marker and is_lyrics_stem(m)]
        if extra_l:
            raise ValueError("meerdere L-regels: aligner ondersteunt één L per systeem")
        l_line, v_lines = _build_aligned_measure(l_toks, voice_rows)
        out_segs[l_marker].append(l_line)
        for m, text in zip(voice_order, v_lines):
            out_segs[m].append(text)

    # Pad each measure so `|` / `||` / specialisations start on the same column.
    widths = [
        max(len(out_segs[m][si].rstrip()) for m in order) for si in range(n_seg)
    ]

    result: dict[str, str] = {}
    for m in order:
        parts: list[str] = []
        if ref_leading:
            parts.append(ref_leading)
            if n_seg:
                parts.append(" ")
        for i, seg in enumerate(out_segs[m]):
            parts.append(seg.rstrip().ljust(widths[i]))
            if i < len(ref_bars):
                parts.append(" ")
                anchor = ""
                if i < len(anchors_by_marker[m]) and anchors_by_marker[m][i]:
                    anchor = anchors_by_marker[m][i] or ""
                parts.append(ref_bars[i] + anchor)
                if i + 1 < n_seg:
                    parts.append(" ")
        result[m] = "".join(parts).rstrip()
    return result


def align_mvsa_text(text: str) -> str:
    """Kolomuitlijning; YAML-frontmatter wordt niet aangeraakt."""
    from .yaml_frontmatter import strip_yaml_frontmatter

    bom = ""
    if text.startswith("\ufeff"):
        bom = "\ufeff"
        text = text[1:]

    fm, body, _ = strip_yaml_frontmatter(text)
    aligned_body = _align_mvsa_body(body)
    if not fm:
        return bom + aligned_body

    if text.startswith("---"):
        close = text.find("\n---", 3)
        if close != -1:
            fm_bytes = text[: close + len("\n---")]
            rest = text[close + len("\n---") :]
            lead = rest[: len(rest) - len(rest.lstrip("\n"))]
            return bom + fm_bytes + lead + aligned_body

    return bom + aligned_body


def _align_mvsa_body(text: str) -> str:
    lines = text.splitlines(keepends=True)
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        raw = line.rstrip("\n\r")
        rid0 = parse_regelidentifier(raw.lstrip())
        if rid0:
            system_lines: list[tuple[str, str | None, str, str]] = []
            j = i
            while j < len(lines):
                r = lines[j].rstrip("\n\r")
                rid = parse_regelidentifier(r.lstrip())
                if not rid:
                    break
                content = r.lstrip()[rid.match_end :].lstrip()
                eol = lines[j][len(r) :]
                system_lines.append((rid.stem_id, rid.ehm, content, eol or "\n"))
                j += 1
            if not system_lines:
                out.append(line)
                i += 1
                continue
            order = [mk for mk, _, _, _ in system_lines]
            contents = {mk: c for mk, _, c, _ in system_lines}
            if not any(is_lyrics_stem(k) for k in order):
                out.extend(lines[i:j])
                i = j
                continue
            try:
                aligned = _align_system_contents(contents, order)
            except ValueError as exc:
                out.extend(lines[i:j])
                print(f"skip system @ line {i + 1}: {exc}", file=sys.stderr)
                i = j
                continue
            for mk, ehm, _, eol in system_lines:
                label = f"{mk}{ehm}" if ehm else mk
                out.append(f"{label}: {aligned[mk]}{eol}")
            i = j
            continue
        out.append(line)
        i += 1
    return "".join(out)

