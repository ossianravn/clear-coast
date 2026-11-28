"""Style-specific drawings and weight treatment in SVG drawing units."""

from dataclasses import dataclass
from math import radians, tan

import pathops

from .geometry import Glyph, path, place, union


@dataclass(frozen=True)
class Style:
    label: str
    weight: int
    angle: int = 0

    @property
    def bold(self):
        return self.weight == 700

    @property
    def psname(self):
        return "ClearCoast-" + self.label.replace(" ", "")

    @property
    def lean(self):
        return tan(radians(self.angle))

    def slant_offset(self, y):
        # Pivot near the middle of the lowercase to balance left/right overhang.
        return self.lean * (60 - y)


STYLES = (
    Style("Regular", 400),
    Style("Bold", 700),
    Style("Italic", 400, 10),
    Style("Bold Italic", 700, 10),
)

# These are drawn upright in the same space as Regular. The shared slant is
# applied after composition, so each accent follows the angle of its letter.
ITALIC_DRAWINGS = {
    "a": """M8.5 42.5 C11 28.7 23 19.5 40.5 19.5 C59.3 19.5 69 30.7 69 48.1
        V82.4 C69 87.4 71.3 89.8 75.3 89.8 L79.5 89.2 L78.3 99.1
        C75.8 100.4 72.8 101 70.1 101 C62 101 57.6 96.6 56.7 89.5
        C50.8 97.7 42 101.5 30.3 101.5 C14.9 101.5 4.5 92.4 4.5 78.7
        C4.5 63.1 17.9 53.2 39.8 53.2 H55 V48 C55 37 50 31 40 31
        C30.6 31 23.8 35.4 21.5 43 Z M55 63.9 H40.3 C26 63.9 18.5 68.8 18.5 78.1
        C18.5 85.6 24.2 90 33 90 C46.4 90 55 80.4 55 67 Z""",
    "f": """M-4 113 C7 114.3 13 109.5 13 98 V32.6 H3.3 V21 H13 V17.5
        C13 2.9 23.4 -5.5 37.2 -5.5 C44 -5.5 49.3 -3.7 53 -1.9 L49 9
        C45.5 7.5 42.6 6.6 38.6 6.6 C31.1 6.6 27.5 10 27.5 18.6 V21 H47 V32.6
        H27.5 V96.8 C27.5 116.7 16.8 126 0.1 126 C-2.2 126 -4.6 125.6 -7 125 Z""",
    "t": """M13 5 L27.5 1 V21 H49.8 V32.6 H27.5 V77
        C27.5 85.3 30.8 89.2 38.1 89.2 C43 89.2 47.2 87.1 51.1 84.2 L54.2 94.4
        C48.8 99.2 42.7 101.5 35.5 101.5 C20.6 101.5 13 92.7 13 78 V32.6 H1.3 V21 H13 Z""",
}


def italic_masters(glyphs):
    for char, drawing in ITALIC_DRAWINGS.items():
        glyphs[char] = Glyph(glyphs[char].advance, path(drawing))


def add_weight(ink, growth, keep_height):
    """Grow each stroke, with less expansion across horizontal strokes."""
    if not len(ink):
        return ink
    # The temporary stretch gives the offset an elliptical pen. Taking the
    # union grows the filled side of each contour, including inside the bowls.
    stretched = place(ink, sy=1.22)
    edge = pathops.Path(stretched)
    edge.stroke(growth, pathops.LineCap.BUTT_CAP, pathops.LineJoin.MITER_JOIN, 2)
    edge.convertConicsToQuads(0.04)
    heavy = place(union(stretched, edge), sy=1 / 1.22)
    _, top, _, bottom = ink.bounds
    if keep_height and bottom - top >= 40:
        _, new_top, _, new_bottom = heavy.bounds
        sy = (bottom - top) / (new_bottom - new_top)
        heavy = place(heavy, y=top - new_top * sy, sy=sy)
    return heavy


# Small internal details get a lighter treatment than full-size letters.
SMALL_FORMS = "ªº¹²³⁰⁴⁵⁶⁷⁸⁹₀₁₂₃₄₅₆₇₈₉¼½¾⅓⅔⅛⅜⅝⅞°©®™‰"
DENSE_FORMS = "@%&æœÆŒßẞ§₩₹"


def bold_glyphs(glyphs):
    # Leave a notch between the crossbar and the bowl of eth at the heavier weight.
    glyphs["ð"] = Glyph(
        glyphs["ð"].advance,
        path("""M21 -3L27 -11C34 -7 40 -3 46 2L61 -7L67 0L53 9
             C70 27 81 46 81 66C81 88 66 101.5 43 101.5C20 101.5 5 86 5 64
             C5 43 20 28 41 28C48 28 54 30 60 34C55 26 48 18 42 13
             L25 21L20 14L35 7Z M67 65C67 50 57 40 43 40C29 40 19.5 50 19.5 65
             C19.5 80 29 89.5 43 89.5C58 89.5 67 80 67 65Z"""),
    )
    for char, glyph in list(glyphs.items()):
        if not len(glyph.ink):
            continue
        growth = 6.2
        if char in SMALL_FORMS:
            growth = 3.25
        elif char in DENSE_FORMS:
            growth = 4.8
        # Keep the dot in zero and the tabular advances consistent across digits.
        expanded = add_weight(glyph.ink, growth, keep_height=True)
        glyphs[char] = Glyph(glyph.advance + growth, place(expanded, x=growth / 2))
    # The regular IJ is tightly fitted. Space its heavier letters individually
    # to keep the lower bar of the I clear of the hook on J.
    i, j = glyphs["I"], glyphs["J"]
    glyphs["Ĳ"] = Glyph(i.advance + j.advance, union(i.ink, place(j.ink, x=i.advance)))
    glyphs[" "] = Glyph(glyphs["0"].advance, glyphs[" "].ink)
