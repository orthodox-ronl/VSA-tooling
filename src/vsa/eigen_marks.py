"""Uitvoeringsaanwijzingen, sprongtekens en volta voor de eigen muziekrenderer (O26–O33).

Alles boven de bovenbalk wordt van binnen naar buiten gestapeld op een
``Skyline``: elk teken komt vrij boven wat er al staat. Norm:
docs/formats/eigen-partituur-svg.md.
"""

from __future__ import annotations

import html
from dataclasses import dataclass, field
from collections.abc import Callable
from typing import Any

from .bravura_glyphs import GLYPHS, STAFF_UNITS

DYNAMIC_GLYPHS: dict[str, str] = {
    "ppp": "dynamicPPP",
    "pp": "dynamicPP",
    "p": "dynamicPiano",
    "mp": "dynamicMP",
    "mf": "dynamicMF",
    "f": "dynamicForte",
    "ff": "dynamicFF",
    "fff": "dynamicFFF",
}
_JUMP_TEXT = {
    "fine": "Fine",
    "to_coda": "To Coda",
    "ds_al_fine": "D.S. al Fine",
    "dc_al_fine": "D.C. al Fine",
    "ds_al_coda": "D.S. al Coda",
    "dc_al_coda": "D.C. al Coda",
}

HAIRPIN_HEIGHT_SP = 1.15  # O28
HAIRPIN_WIDTH_SP = 0.12
HAIRPIN_MIN_SP = 3.0
MARK_GAP_SP = 0.35
# Cesuur kruist de bovenste balklijn; de ademkomma staat erboven (O30).
CAESURA_BELOW_LINE_SP = 1.0
BREATH_ABOVE_LINE_SP = 0.5
AFTER_NOTE_PAD = 3.0
# Aantal keren herhalen: groter dan gewone tekst, met lucht eronder.
REPEAT_COUNT_SCALE = 1.6
REPEAT_COUNT_GAP_SP = 0.8


def _scale(sp: float) -> float:
    return sp / STAFF_UNITS


def glyph_box(name: str, sp: float) -> tuple[float, float, float]:
    """``(breedte, boven de basislijn, onder de basislijn)`` in tekeneenheden."""
    _d, x0, y0, x1, y1 = GLYPHS[name]
    k = _scale(sp)
    return (x1 - x0) * k, y1 * k, -y0 * k


def _glyph(name: str, left: float, baseline: float, css: str, sp: float) -> str:
    d, x0, _y0, _x1, _y1 = GLYPHS[name]
    k = _scale(sp)
    return (
        f'<path class="{css}" d="{d}" fill="black" '
        f'transform="translate({left - x0 * k:.2f},{baseline:.2f}) '
        f'scale({k:.5f},{-k:.5f})"/>'
    )


def trailing_mark_width(marks: dict[str, Any], sp: float) -> float:
    """Ruimte die een cesuur of adem ná de noot nodig heeft (O30)."""
    width = 0.0
    if marks.get("caesura"):
        width = max(width, glyph_box("caesura", sp)[0])
    if marks.get("breath"):
        width = max(width, glyph_box("breathMarkComma", sp)[0])
    return width + 2 * AFTER_NOTE_PAD if width else 0.0


@dataclass
class Skyline:
    """Bezette vlakken boven de bovenbalk; ``y`` loopt omlaag."""

    floor: float  # bovenste balklijn
    boxes: list[tuple[float, float, float]] = field(default_factory=list)

    def add(self, x0: float, x1: float, top: float) -> None:
        self.boxes.append((x0, x1, top))

    def top(self, x0: float, x1: float) -> float:
        return min(
            [self.floor] + [t for a, b, t in self.boxes if a < x1 and b > x0]
        )

    def baseline(self, x0: float, x1: float, below: float, gap: float) -> float:
        """Laagste basislijn waarop een teken vrij boven alles in x0..x1 staat."""
        return self.top(x0, x1) - gap - below

    def highest(self) -> float:
        return min([self.floor] + [t for _a, _b, t in self.boxes])


@dataclass
class MeasureBox:
    """Wat de aanwijzingen van één getekende maat moeten weten."""

    index: int  # maatindex in het stuk
    measure: dict[str, Any]
    voices: dict[str, list[Any]]
    centers: dict[tuple[str, int], tuple[float, float]]
    left: float
    right: float  # linkerkant van de rechter maatstreep


CUE_RIGHT_GAP = 14.0  # zelfde marge als in de maatbreedte (eigen_svg, cue_w + 14)


def collapse_cue_lines(
    cue_regels: list[str],
    available: float,
    text_width: Callable[[str], float],
) -> list[str]:
    """O7a: een cue van meer regels klapt in tot één regel als die past.

    ``available`` is de breedte vanaf de linkerrand van de cue-maat tot de
    rechterstreep van de laatste maat waar de regel nog over mag (de volgende
    maten van het systeem zonder eigen cue tellen mee). De regels worden met één spatie aan elkaar gezet; past die
    ene regel (met ``CUE_RIGHT_GAP`` marge) niet, dan blijft de tekst staan
    zoals hij is. De onderste regel blijft op de baseline van O7.
    """
    if len(cue_regels) < 2:
        return cue_regels
    joined = " ".join(cue_regels)
    if text_width(joined) + CUE_RIGHT_GAP <= available:
        return [joined]
    return cue_regels


def _open_hairpin_before(doc_measures: list[dict[str, Any]], index: int) -> str | None:
    open_kind: str | None = None
    for measure in doc_measures[:index]:
        for ev in (measure.get("voices") or {}).get("S") or []:
            marks = ev.get("marks") or {}
            if marks.get("wedgeStart"):
                open_kind = str(marks["wedgeStart"])
            if marks.get("wedgeStop"):
                open_kind = None
    return open_kind


def _open_volta_before(doc_measures: list[dict[str, Any]], index: int) -> str | None:
    number: str | None = None
    for measure in doc_measures[:index]:
        ending = measure.get("ending") or {}
        if ending.get("start"):
            number = str(ending["start"])
        if ending.get("stop"):
            number = None
    return number


def _note_time_marks(
    box: MeasureBox, voices: tuple[str, str], key: str
) -> list[Any]:
    """Noten op één balk met aanwijzing *key*, hoogstens één per tijdstip.

    De eerste stem van het paar gaat voor; de tweede telt alleen mee als zijn
    noot niet samenvalt met een noot van de eerste stem met dezelfde
    aanwijzing.
    """
    chosen: list[Any] = []
    for letter in voices:
        for ev in box.voices.get(letter) or []:
            if not ev.marks.get(key) or (letter, ev.index) not in box.centers:
                continue
            if any(ev.start < c.end and c.start < ev.end for c in chosen):
                continue
            chosen.append(ev)
    return chosen


def _next_ink_left(
    box: MeasureBox, end: float, head_half: Callable[[Any], float]
) -> float:
    """Linkerkant van de eerste kop op of na tijd *end*, anders de maatstreep."""
    xs = [
        box.centers[(letter, ev.index)][0] - head_half(ev)
        for letter, evs in box.voices.items()
        for ev in evs
        if (letter, ev.index) in box.centers and ev.start >= end - 1e-9
    ]
    return min(xs, default=box.right)


@dataclass
class MarkPainter:
    parts: list[str]
    sky: Skyline
    sp: float
    head_half: Callable[[Any], float]
    text_width: Callable[[str, float], float]
    text_face: Callable[[float], str]
    text_pt: float
    pt_to_px: float
    ink_bottom: float = 0.0

    # -- noot-gebonden tekens ------------------------------------------------
    def fermatas(self, boxes: list[MeasureBox], bass_floor: float) -> None:
        """O29."""
        sp = self.sp
        for box in boxes:
            for ev in _note_time_marks(box, ("S", "A"), "fermata"):
                cx = box.centers[(ev.voice, ev.index)][0]
                w, above, below = glyph_box("fermataAbove", sp)
                y = self.sky.baseline(cx - w / 2, cx + w / 2, below, MARK_GAP_SP * sp)
                self.parts.append(
                    _glyph("fermataAbove", cx - w / 2, y, "fermata above", sp)
                )
                self.sky.add(cx - w / 2, cx + w / 2, y - above)
            for ev in _note_time_marks(box, ("T", "B"), "fermata"):
                cx, cy = box.centers[(ev.voice, ev.index)]
                w, above, below = glyph_box("fermataBelow", sp)
                # Onder de balk, en onder een omlaag wijzende stok (bas).
                low = max(bass_floor, cy + (3.0 * sp if ev.voice == "B" else 0.5 * sp))
                y = low + MARK_GAP_SP * sp + above
                self.parts.append(
                    _glyph("fermataBelow", cx - w / 2, y, "fermata below", sp)
                )
                self.ink_bottom = max(self.ink_bottom, y + below)

    def breaks(self, boxes: list[MeasureBox], bass_top: float) -> None:
        """O30: cesuur en adem op beide balken, ná de noot."""
        sp = self.sp
        specs = (
            ("caesura", "caesura", CAESURA_BELOW_LINE_SP * sp),
            ("breath", "breathMarkComma", -BREATH_ABOVE_LINE_SP * sp),
        )
        for box in boxes:
            for key, name, drop in specs:
                w, above, _below = glyph_box(name, sp)
                for voices, line in ((("S", "A"), self.sky.floor), (("T", "B"), bass_top)):
                    for ev in _note_time_marks(box, voices, key):
                        cx = box.centers[(ev.voice, ev.index)][0]
                        left = _next_ink_left(box, ev.end, self.head_half)
                        x = max(
                            cx + self.head_half(ev) + 1.0,
                            left - AFTER_NOTE_PAD - w,
                        )
                        y = line + drop
                        self.parts.append(_glyph(name, x, y, key, sp))
                        if line == self.sky.floor:
                            self.sky.add(x, x + w, y - above)

    # -- dynamiek en haarspelden ---------------------------------------------
    def dynamics_and_hairpins(
        self,
        boxes: list[MeasureBox],
        doc_measures: list[dict[str, Any]],
        content_start: float,
        content_end: float,
    ) -> None:
        """O27/O28: aaneensluitende tekens delen één hoogte."""
        if not boxes:
            return
        sp = self.sp
        dyns: list[tuple[float, float, str]] = []  # (x0, x1, naam)
        pins: list[tuple[float, float, str, bool, bool]] = []
        open_kind = _open_hairpin_before(doc_measures, boxes[0].index)
        open_x = content_start
        continued = open_kind is not None
        for box in boxes:
            for ev in box.voices.get("S") or []:
                if ("S", ev.index) not in box.centers:
                    continue
                cx = box.centers[("S", ev.index)][0]
                name = DYNAMIC_GLYPHS.get(str(ev.marks.get("dynamics") or ""))
                dyn_right = None
                if name:
                    w = glyph_box(name, sp)[0]
                    dyns.append((cx - w / 2, cx + w / 2, name))
                    dyn_right = cx + w / 2
                if ev.marks.get("wedgeStart"):
                    open_kind = str(ev.marks["wedgeStart"])
                    open_x = (
                        dyn_right + 0.4 * sp
                        if dyn_right is not None
                        else cx - self.head_half(ev)
                    )
                    continued = False
                if ev.marks.get("wedgeStop") and open_kind:
                    end = _next_ink_left(box, ev.end, self.head_half) - 0.5 * sp
                    end = max(end, cx + self.head_half(ev))
                    pins.append((open_x, end, open_kind, continued, False))
                    open_kind = None
        if open_kind:
            pins.append((open_x, content_end - 0.5 * sp, open_kind, continued, True))

        # Een volgende dynamiek begrenst de haarspeld; houd een minimumlengte.
        fitted = []
        for x0, x1, kind, cont, more in pins:
            for a, _b, _n in dyns:
                if x0 < a < x1 + 0.4 * sp:
                    x1 = a - 0.4 * sp
            x1 = max(x1, x0 + HAIRPIN_MIN_SP * sp)
            fitted.append((x0, x1, kind, cont, more))

        # Groepeer wat elkaar raakt of (bijna) aansluit, en zet elke groep op
        # één basislijn.
        items: list[tuple[float, float, str, Any]] = [
            (a, b, "dyn", name) for a, b, name in dyns
        ] + [(p[0], p[1], "pin", p) for p in fitted]
        items.sort(key=lambda item: (item[0], item[1]))
        groups: list[list[tuple[float, float, str, Any]]] = []
        reach = float("-inf")
        for item in items:
            if groups and item[0] <= reach + 1.0 * sp:
                groups[-1].append(item)
            else:
                groups.append([item])
            reach = max(reach, item[1])
        for group in groups:
            y = min(self._dynamic_baseline(item) for item in group)
            for x0, x1, kind, data in group:
                if kind == "dyn":
                    _w, above, _below = glyph_box(data, sp)
                    self.parts.append(_glyph(data, x0, y, "dynamic", sp))
                else:
                    self._hairpin(data, y)
                    above = (0.5 + HAIRPIN_HEIGHT_SP / 2) * sp
                self.sky.add(x0, x1, y - above)

    def _dynamic_baseline(self, item: tuple[float, float, str, Any]) -> float:
        x0, x1, kind, data = item
        if kind == "dyn":
            below = glyph_box(data, self.sp)[2]
        else:
            below = (HAIRPIN_HEIGHT_SP / 2 - 0.5) * self.sp
        return self.sky.baseline(x0, x1, below, MARK_GAP_SP * self.sp)

    def _hairpin(self, pin: tuple[float, float, str, bool, bool], baseline: float) -> None:
        x0, x1, kind, continued, more = pin
        mid = baseline - 0.5 * self.sp  # halve hoogte van de dynamiekletters
        half = HAIRPIN_HEIGHT_SP * self.sp / 2
        # Openingen links en rechts; over een systeemgrens blijft de punt open.
        if kind == "crescendo":
            left = half * 0.5 if continued else 0.0
            right = half
        else:
            left = half
            right = half * 0.5 if more else 0.0
        self.parts.append(
            f'<path class="hairpin" data-kind="{html.escape(kind)}" '
            f'd="M {x0:.2f} {mid - left:.2f} L {x1:.2f} {mid - right:.2f} '
            f'M {x0:.2f} {mid + left:.2f} L {x1:.2f} {mid + right:.2f}" '
            f'fill="none" stroke="black" stroke-width="{HAIRPIN_WIDTH_SP * self.sp:.2f}"/>'
        )

    # -- tekst ----------------------------------------------------------------
    def _text(
        self,
        css: str,
        text: str,
        x: float,
        *,
        pt: float,
        style: str,
        right_edge: float | None = None,
        limit: float | None = None,
    ) -> None:
        size = pt * self.pt_to_px
        width = self.text_width(text, pt) * (1.05 if style == "bold" else 1.0)
        if right_edge is not None:
            x = right_edge - width
        elif limit is not None:
            x = min(x, limit - width)
        pad = 0.4 * self.sp
        y = self.sky.baseline(x - pad, x + width + pad, 0.22 * size, MARK_GAP_SP * self.sp)
        extra = {
            "italic": ' font-style="italic"',
            "bold": ' style="font-weight:600"',
            "": "",
        }[style]
        face = self.text_face(pt)
        if style == "bold":
            face = face.replace('font-weight="400"', 'font-weight="600"')
            extra = ""
        self.parts.append(
            f'<text class="{css}" x="{x:.1f}" y="{y:.1f}" {face}{extra}>'
            f"{html.escape(text)}</text>"
        )
        self.sky.add(x, x + width, y - 0.75 * size)

    def words(self, boxes: list[MeasureBox], content_end: float) -> None:
        """O31: ``rit.`` en ``a tempo`` bij de noot."""
        for box in boxes:
            for ev in box.voices.get("S") or []:
                text = str(ev.marks.get("words") or "")
                if text and ("S", ev.index) in box.centers:
                    x = box.centers[("S", ev.index)][0] - self.head_half(ev)
                    self._text(
                        "direction-words", text, x,
                        pt=self.text_pt, style="italic", limit=content_end,
                    )

    def cues(
        self,
        boxes: list[MeasureBox],
        lines_of: Callable[[dict[str, Any]], list[str]],
        base_y: float,
    ) -> None:
        """O7/O26: onderste regel op de 6e balklijn, hoger als daar iets staat."""
        step = self.text_pt * self.pt_to_px + 2.0
        for n, box in enumerate(boxes):
            lines = lines_of(box.measure)
            if not lines:
                continue
            # O7a: de ene regel mag doorlopen in de volgende maten van dit
            # systeem zolang die zelf geen cue hebben.
            end = box.right
            for volgende in boxes[n + 1 :]:
                if lines_of(volgende.measure):
                    break
                end = volgende.right
            lines = collapse_cue_lines(
                lines,
                end - box.left,
                lambda t: self.text_width(t, self.text_pt),
            )
            size = self.text_pt * self.pt_to_px
            width = max(self.text_width(t, self.text_pt) for t in lines)
            free = self.sky.baseline(
                box.left, box.left + width, 0.22 * size, 0.1 * self.sp
            )
            # Alleen tekens boven de balk duwen de tekst omhoog, niet de balk zelf.
            last = base_y
            if self.sky.top(box.left, box.left + width) < base_y - 0.5:
                last = min(base_y, free)
            y = last - step * (len(lines) - 1)
            top = y - 0.8 * size
            for text in lines:
                self.parts.append(
                    f'<text class="cue" x="{box.left:.1f}" y="{y:.1f}" '
                    f"{self.text_face(self.text_pt)}>{html.escape(text)}</text>"
                )
                y += step
            self.sky.add(box.left, box.left + width, top)
        # O36: aanwijzing aan het eind van de maat, rechts uitgelijnd.
        for box in boxes:
            for cue in box.measure.get("cues") or []:
                text = str(cue.get("text") or "").strip()
                if cue.get("anchor") != "measure-end" or not text:
                    continue
                size = self.text_pt * self.pt_to_px
                width = self.text_width(text, self.text_pt)
                x0 = box.right - width
                y = base_y
                if self.sky.top(x0, box.right) < base_y - 0.5:
                    y = min(base_y, self.sky.baseline(x0, box.right, 0.22 * size, 0.1 * self.sp))
                self.parts.append(
                    f'<text class="cue" x="{box.right:.1f}" y="{y:.1f}" text-anchor="end" '
                    f"{self.text_face(self.text_pt)}>{html.escape(text)}</text>"
                )
                self.sky.add(x0, box.right, y - 0.8 * size)

    # -- herhalen: meer dan twee keer -----------------------------------------
    def repeat_counts(self, boxes: list[MeasureBox]) -> None:
        """Groot ``3\u00d7`` boven de herhaalstreep, zodat zangers niet hoeven te tellen."""
        pt = self.text_pt * REPEAT_COUNT_SCALE
        size = pt * self.pt_to_px
        for box in boxes:
            times = box.measure.get("repeatTimes")
            right = str((box.measure.get("bar") or {}).get("right") or "")
            if not times or not right.startswith("repeat-end"):
                continue
            text = f"{times}\u00d7"
            x0 = box.right - self.text_width(text, pt)
            y = self.sky.baseline(x0, box.right, 0.1 * size, REPEAT_COUNT_GAP_SP * self.sp)
            self.parts.append(
                f'<text class="repeat-count" x="{box.right:.1f}" y="{y:.1f}" text-anchor="end" '
                f'{self.text_face(pt)} style="font-weight:bold">{html.escape(text)}</text>'
            )
            self.sky.add(x0 - 0.5 * self.sp, box.right, y - 0.8 * size)

    # -- volta, sprongtekens, tempo -------------------------------------------
    def voltas(
        self,
        boxes: list[MeasureBox],
        doc_measures: list[dict[str, Any]],
        content_start: float,
    ) -> None:
        """O33."""
        if not boxes:
            return
        sp = self.sp
        number = _open_volta_before(doc_measures, boxes[0].index)
        start_x: float | None = content_start if number else None
        has_hook = False
        spans: list[tuple[float, float, str, bool, bool]] = []
        for box in boxes:
            ending = box.measure.get("ending") or {}
            if ending.get("start"):
                number = str(ending["start"])
                start_x = box.left + 1.0
                has_hook = True
            if ending.get("stop") and start_x is not None:
                right = str((box.measure.get("bar") or {}).get("right") or "")
                spans.append(
                    (start_x, box.right, number or "", has_hook, right.startswith("repeat-end"))
                )
                number, start_x = None, None
        if start_x is not None:
            spans.append((start_x, boxes[-1].right, number or "", has_hook, False))
        hook = 1.2 * sp
        size = self.text_pt * self.pt_to_px
        if not spans:
            return
        # Alle haken van een systeem op één hoogte, vrij boven alles eronder.
        highest = min(self.sky.top(x0, x1) for x0, x1, *_rest in spans)
        y = highest - MARK_GAP_SP * sp - max(hook, size)
        for x0, x1, label, left_hook, right_hook in spans:
            d = (
                f"M {x0:.1f} {y + hook:.1f} V {y:.1f} H {x1:.1f}"
                if left_hook
                else f"M {x0:.1f} {y:.1f} H {x1:.1f}"
            )
            if right_hook:
                d += f" V {y + hook:.1f}"
            self.parts.append(
                f'<path class="volta" data-number="{html.escape(label)}" d="{d}" '
                f'fill="none" stroke="black" stroke-width="1.3"/>'
            )
            if left_hook and label:
                self.parts.append(
                    f'<text class="volta-number" x="{x0 + 4:.1f}" y="{y + size * 0.85:.1f}" '
                    f"{self.text_face(self.text_pt)}>{html.escape(label)}.</text>"
                )
            self.sky.add(x0, x1, y)

    def jumps_and_tempo(self, boxes: list[MeasureBox], content_end: float) -> None:
        """O31/O32."""
        sp = self.sp
        for box in boxes:
            keys = [str(k) for k in box.measure.get("navigation") or []]
            for key in keys:
                if key in ("segno", "coda"):
                    w, above, below = glyph_box(key, sp)
                    x = box.left
                    y = self.sky.baseline(x, x + w, below, MARK_GAP_SP * sp)
                    self.parts.append(_glyph(key, x, y, f"nav-sign {key}", sp))
                    self.sky.add(x, x + w, y - above)
            texts = [_JUMP_TEXT[k] for k in keys if k in _JUMP_TEXT]
            if texts:
                self._text(
                    "nav-mark", "  ".join(texts), 0.0,
                    pt=self.text_pt, style="bold", right_edge=box.right,
                )
        for box in boxes:
            label = str((box.measure.get("tempo") or {}).get("label") or "")
            if label:
                x = box.left
                for key in box.measure.get("navigation") or []:
                    if key in ("segno", "coda"):
                        x = box.left + glyph_box(key, sp)[0] + sp
                self._text(
                    "tempo-mark", label, x,
                    pt=self.text_pt * 1.1, style="bold", limit=content_end,
                )
