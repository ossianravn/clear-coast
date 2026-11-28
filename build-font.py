# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "fonttools==4.69.1",
#   "brotli==1.2.1",
#   "skia-pathops==0.9.2",
# ]
# ///
"""Build Clear Coast Regular as desktop OpenType, TrueType, and web WOFF2."""

import unicodedata as ud
from pathlib import Path
from tempfile import TemporaryDirectory

import pathops
from fontTools.agl import UV2AGL
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

from fontbuild.accents import BOTTOM, MARKS, TOP, add_accents, base_anchor
from fontbuild.characters import add_characters
from fontbuild.geometry import Glyph, path, read_masters
from fontbuild.spacing import KERN

ROOT = Path(__file__).resolve().parent
SCALE = 7
EM = 1000
BASELINE = 700
FAMILY = "Clear Coast"
PSNAME = "ClearCoast-Regular"
VERSION = "1.000"
# OpenType timestamps count seconds from 1904-01-01. Pin the release date.
RELEASE_TIME = 3878668800


def name(char):
    return UV2AGL.get(ord(char), f"uni{ord(char):04X}")


def anchor(x, y):
    return f"<anchor {round(x * SCALE)} {round(BASELINE - y * SCALE)}>"


def layout(g):
    lines = ["languagesystem DFLT dflt;", "languagesystem latn dflt;"]
    # Mark glyphs are stored around (0, baseline) in font units. The base
    # anchors are absolute; the mark attachment point is its own origin.
    for char in MARKS:
        lines.append(
            f"markClass {name(char)} {anchor(0, 0)} @{'above' if char in TOP else 'ogonek' if char == chr(0x328) else 'below'};"
        )

    # Canonical compositions cover keyboard input and the special side carons.
    lines.append("feature ccmp {")
    decomposed = [(ud.normalize("NFD", c), c) for c in g]
    for parts, char in sorted(decomposed, key=lambda pair: -len(pair[0])):
        if len(parts) > 1 and all(p in g for p in parts):
            lines.append(f"sub {' '.join(map(name, parts))} by {name(char)};")
    top_class = "[" + " ".join(map(name, TOP)) + "]"
    for ch, dotless in [("i", "ı"), ("j", "ȷ")]:
        lines.append(f"sub {name(ch)}' {top_class} by {name(dotless)};")
    lines.append("} ccmp;")

    lines.append("feature mark {")
    for char, glyph in g.items():
        if not ud.category(char).startswith("L"):
            continue
        top = anchor(*base_anchor(char, glyph, TOP[0]))
        bottom = anchor(*base_anchor(char, glyph, BOTTOM[0]))
        ogonek = anchor(*base_anchor(char, glyph, "\u0328"))
        lines.append(f"pos base {name(char)} {top} mark @above {bottom} mark @below {ogonek} mark @ogonek;")
    lines.append("} mark;")
    lines.append("feature mkmk {")
    for ch in MARKS:
        _, ymin, _, ymax = g[ch].ink.bounds
        if ch in TOP:
            lines.append(f"pos mark {name(ch)} {anchor(0, ymin + 1)} mark @above;")
        else:
            lines.append(f"pos mark {name(ch)} {anchor(0, ymax + 2)} mark @below;")
    lines.append("} mkmk;")

    lines.extend(["feature kern {", "lookupflag IgnoreMarks;"])
    for pair, value in KERN.items():
        classes = []
        for letter in pair:
            variants = [name(c) for c in g if ud.normalize("NFD", c)[0] == letter]
            classes.append("[" + " ".join(variants) + "]")
        lines.append(f"pos {classes[0]} {classes[1]} {round(value * SCALE)};")
    lines.append("} kern;")
    return "\n".join(lines)


def build_font(g, features, out, truetype):
    glyphs = {
        ".notdef": Glyph(
            86,
            path(
                "M8 0H78V100H8Z M18 10V90H68V10Z "
                "M23 70L36 51L23 31L30 27L42 45L54 27L61 31L48 51L61 70L54 75L42 57L30 75Z"
            ),
        )
    }
    glyphs.update({name(c): g[c] for c in sorted(g)})
    assert len(glyphs) == len(g) + 1
    fb = FontBuilder(EM, isTTF=truetype)
    fb.setupGlyphOrder(list(glyphs))
    fb.setupCharacterMap({ord(c): name(c) for c in g})
    shapes, metrics = {}, {}
    for glyphname, glyph in glyphs.items():
        width = round(glyph.advance * SCALE)
        ink = glyph.ink.transform(SCALE, 0, 0, -SCALE, 0, BASELINE)
        ink = pathops.simplify(ink, clockwise=truetype)
        lsb = round(ink.bounds[0]) if len(ink) else 0
        if truetype:
            pen = TTGlyphPen(None)
            ink.draw(Cu2QuPen(pen, max_err=0.45, reverse_direction=False))
            outline = pen.glyph()
            if outline.numberOfContours:
                outline.recalcBounds(None)
                lsb = outline.xMin
        else:
            pen = T2CharStringPen(width, None)
            ink.draw(pen)
            outline = pen.getCharString()
        shapes[glyphname] = outline
        metrics[glyphname] = (width, lsb)
    if truetype:
        fb.setupGlyf(shapes)
    else:
        fb.setupCFF(
            PSNAME,
            {"FullName": FAMILY + " Regular", "FamilyName": FAMILY, "Weight": "Regular", "version": VERSION},
            shapes,
            {},
        )
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=948, descent=-252, lineGap=0)
    fb.setupNameTable(
        {
            "familyName": FAMILY,
            "styleName": "Regular",
            "fullName": FAMILY + " Regular",
            "psName": PSNAME,
            "uniqueFontIdentifier": f"{PSNAME};{VERSION}",
            "version": "Version " + VERSION,
            "vendorURL": "https://github.com/ossianravn/clear-coast",
        }
    )
    limits = [glyph.ink.bounds for glyph in glyphs.values() if len(glyph.ink)]
    fb.setupOS2(
        version=4,
        usWeightClass=400,
        usWidthClass=5,
        fsSelection=0xC0,
        fsType=0,
        sTypoAscender=948,
        sTypoDescender=-252,
        sTypoLineGap=0,
        usWinAscent=max(948, round(BASELINE - min(b[1] for b in limits) * SCALE) + 1),
        usWinDescent=max(252, round(max(b[3] for b in limits) * SCALE - BASELINE) + 1),
        sxHeight=553,
        sCapHeight=700,
        usDefaultChar=0,
        usBreakChar=32,
        yStrikeoutSize=53,
        yStrikeoutPosition=294,
    )
    fb.font["OS/2"].recalcCodePageRanges(fb.font)
    fb.setupPost(underlinePosition=-86, underlineThickness=54)
    fb.font["head"].fontRevision = float(VERSION)
    fb.font["head"].created = fb.font["head"].modified = RELEASE_TIME
    fb.font.recalcTimestamp = False
    addOpenTypeFeaturesFromString(fb.font, features)
    fb.save(out)


def main():
    glyphs = read_masters(ROOT / "drawings.svg")
    add_characters(glyphs)
    add_accents(glyphs)
    features = layout(glyphs)
    dest = ROOT / "fonts"
    dest.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=dest) as folder:
        staging = Path(folder)
        build_font(glyphs, features, staging / (PSNAME + ".otf"), False)
        ttf = staging / (PSNAME + ".ttf")
        build_font(glyphs, features, ttf, True)
        with TTFont(ttf, recalcTimestamp=False) as web:
            web.flavor = "woff2"
            web.save(staging / (PSNAME + ".woff2"))
        for file in sorted(staging.iterdir()):
            with TTFont(file) as check:
                assert set(check.getBestCmap()) == set(map(ord, glyphs))
                assert {"GDEF", "GPOS", "GSUB"}.issubset(check.keys())
        for file in sorted(staging.iterdir()):
            file.replace(dest / file.name)
    print(f"{FAMILY} Regular {VERSION}: {len(glyphs)} Unicode characters, OTF / TTF / WOFF2.")


if __name__ == "__main__":
    main()
