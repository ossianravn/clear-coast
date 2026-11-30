"""Style-specific drawings and weight treatment in SVG drawing units."""

from dataclasses import dataclass
from math import radians, tan

import pathops

from .geometry import Glyph, cut, path, place, union
from .light_drawings import light_outlines


@dataclass(frozen=True)
class Style:
    weight_name: str
    weight: int
    factor: float  # Stroke offset relative to the approved Bold drawing.
    angle: int = 0

    @property
    def label(self):
        if self.angle:
            return "Italic" if self.weight == 400 else self.weight_name + " Italic"
        return self.weight_name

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


WEIGHTS = (
    ("Thin", 100, -1.45),
    ("Extra Light", 200, -0.95),
    ("Light", 300, -0.48),
    ("Regular", 400, 0),
    ("Medium", 500, 1 / 3),
    ("Semi Bold", 600, 2 / 3),
    ("Bold", 700, 1),
    ("Extra Bold", 800, 1.45),
    ("Black", 900, 1.9),
)
STYLES = tuple(Style(name, weight, factor, angle) for name, weight, factor in WEIGHTS for angle in (0, 10))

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


def offset_outline(ink, growth, join, miter_limit=2):
    edge = pathops.Path(ink)
    edge.stroke(abs(growth), pathops.LineCap.BUTT_CAP, join, miter_limit)
    edge.convertConicsToQuads(0.04)
    return union(ink, edge) if growth > 0 else cut(ink, edge)


def add_weight(ink, growth, keep_height, corner_fraction=0):
    """Offset both edges of each stroke. Horizontal strokes change more gradually."""
    if not growth or not len(ink):
        return ink
    # The temporary stretch gives the offset an elliptical pen. Cutting the
    # edge away thins a stroke. Adding it thickens the stroke.
    stretched = place(ink, sy=1.22)
    if corner_fraction:
        # Reach farther into sharp corners on the first inset. Round the rest
        # of the cut to leave enough ink to connect the diagonals of v and w.
        corner_growth = growth * corner_fraction
        stretched = offset_outline(stretched, corner_growth, pathops.LineJoin.MITER_JOIN, 4.5)
        offset = offset_outline(stretched, growth - corner_growth, pathops.LineJoin.ROUND_JOIN)
    else:
        offset = offset_outline(stretched, growth, pathops.LineJoin.MITER_JOIN)
    result = place(offset, sy=1 / 1.22)
    _, top, _, bottom = ink.bounds
    if keep_height and bottom - top >= 40:
        _, new_top, _, new_bottom = result.bounds
        sy = (bottom - top) / (new_bottom - new_top)
        result = place(result, y=top - new_top * sy, sy=sy)
    return result


# Small internal details get a lighter treatment than full-size letters.
SMALL_FORMS = "ªº¹²³⁰⁴⁵⁶⁷⁸⁹₀₁₂₃₄₅₆₇₈₉¼½¾⅓⅔⅛⅜⅝⅞°©®™‰"
DENSE_FORMS = "@%&æœÆŒßẞ§₩₹"


def apply_weight(glyphs, style):
    factor = style.factor
    if not factor:
        return
    light_style = style.weight <= 200
    normal_growth = 6.2
    dense_growth = 4.8
    light_letters = light_outlines(normal_growth * factor, dense_growth * factor, bool(style.angle)) if light_style else {}
    # Leave a notch between the crossbar and the bowl of eth at the heavier weight.
    if factor > 0:
        glyphs["ð"] = Glyph(
            glyphs["ð"].advance,
            path("""M21 -3L27 -11C34 -7 40 -3 46 2L61 -7L67 0L53 9
                 C70 27 81 46 81 66C81 88 66 101.5 43 101.5C20 101.5 5 86 5 64
                 C5 43 20 28 41 28C48 28 54 30 60 34C55 26 48 18 42 13
                 L25 21L20 14L35 7Z M67 65C67 50 57 40 43 40C29 40 19.5 50 19.5 65
                 C19.5 80 29 89.5 43 89.5C58 89.5 67 80 67 65Z"""),
        )
    # Give paired punctuation more space once its original Bold spacing runs out.
    if factor > 1:
        extra = (factor - 1) * 8
        for pair, single, spacing in (
            ('"', "'", 22), ("“", "‘", 23), ("”", "’", 23), ("„", "‚", 23),
            ("«", "‹", 27), ("»", "›", 27), ("″", "′", 20), ("‟", "‛", 23),
        ):
            ink = glyphs[single].ink
            glyphs[pair] = Glyph(glyphs[pair].advance + extra, union(ink, place(ink, x=spacing + extra)))
    for char, glyph in list(glyphs.items()):
        if not len(glyph.ink):
            continue
        growth = normal_growth
        if char in SMALL_FORMS:
            growth = 3.25
        elif char in DENSE_FORMS:
            growth = dense_growth
        # Keep the dot in zero and the tabular advances consistent across digits.
        if factor < 0 and char in "øØ":
            growth = 4.8
        if factor < 0 and char in "%¢⁄*#¥₺≠":
            growth = 3.8
        # On compact glyphs reserve room for the hook, loop or second bar.
        if factor > 1 and char in "fƒðℓ±≤≥‰™":
            growth *= 1 + (factor - 1) * 0.45
        elif factor > 1 and char == "₩":
            growth *= 1 + (factor - 1) * 0.18
        else:
            growth *= factor
        if char in light_letters:
            glyphs[char] = Glyph(glyph.advance + growth, light_letters[char])
            continue
        # The loop in script l and the small glyphs need the original corner cut.
        corner_fraction = 0
        if light_style and char not in SMALL_FORMS and char != "ℓ":
            corner_fraction = 0.6
        expanded = add_weight(glyph.ink, growth, keep_height=True, corner_fraction=corner_fraction)
        glyphs[char] = Glyph(glyph.advance + growth, place(expanded, x=growth / 2))
    if light_style:
        apostrophe_n = glyphs["ŉ"]
        glyphs["ŉ"] = Glyph(apostrophe_n.advance, union(glyphs["’"].ink, place(glyphs["n"].ink, x=26)))
    # The regular IJ is tightly fitted. Space its heavier letters individually
    # to keep the lower bar of the I clear of the hook on J.
    if factor > 0:
        i, j = glyphs["I"], glyphs["J"]
        glyphs["Ĳ"] = Glyph(i.advance + j.advance, union(i.ink, place(j.ink, x=i.advance)))
    glyphs[" "] = Glyph(glyphs["0"].advance, glyphs[" "].ink)
