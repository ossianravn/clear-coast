# /// script
# requires-python = ">=3.10"
# dependencies = ["fonttools==4.69.1", "brotli==1.2.1", "uharfbuzz==0.57.0"]
# ///
"""Check exported coverage, contours, metrics, and shaping in each delivered format."""

import re
import unicodedata as ud
from io import BytesIO
from math import radians, tan
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import uharfbuzz as hb
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.pointInsidePen import PointInsidePen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
FONT_DIR = ROOT / "fonts"
WEIGHTS = ["Thin", "Extra Light", "Light", "Regular", "Medium", "Semi Bold", "Bold", "Extra Bold", "Black"]
STYLES = [
    (("Italic" if weight == 400 else name + " Italic") if italic else name, weight, italic)
    for weight, name in zip(range(100, 1000, 100), WEIGHTS)
    for italic in (False, True)
]
REQUIRED = {*range(0x20, 0x7F), *range(0xA0, 0x180)}
EXTRA = "ẞșțȘȚ‘’“”«»–—…•€£¥₹₩₺₽©®™←→±×÷≠≤≥"
SAMPLES = [
    "Blåbærgrød på Ærø. Øresund.",
    "L'œuvre coûte 25,50 €.",
    "Straße · Łódź · Dvořák · Știință · İstanbul · Ģirts · Þingvellir",
    "„Příliš žluťoučký kůň“ — ½ + ¼ = ¾",
    "Il1 O0 rn m ag",
]


def shape(font, text, features=None):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, features or {})
    return [
        (i.codepoint, p.x_advance, p.y_advance, p.x_offset, p.y_offset)
        for i, p in zip(buf.glyph_infos, buf.glyph_positions)
    ]


def upright_outline(glyphset, name, italic):
    outline = RecordingPen()
    slant = tan(radians(10)) if italic else 0
    glyphset[name].draw(TransformPen(outline, (1, 0, -slant, 1, 0, 0)))
    bounds = BoundsPen(None)
    outline.replay(bounds)
    return outline, bounds.bounds


def ink_at(outline, point):
    pen = PointInsidePen(None, point)
    outline.replay(pen)
    return pen.getResult()


def verify_light_joins(glyphset, cmap, italic, filename):
    outline, (left, bottom, right, top) = upright_outline(glyphset, cmap[ord("v")], italic)
    center = (left + right) / 2
    # Leave ink at the tip, with an open gap between the diagonals just above it.
    for fraction, filled in ((0.05, True), (0.16, False)):
        point = (center, bottom + (top - bottom) * fraction)
        assert ink_at(outline, point) == filled, f"{filename.name}: wrong ink at {fraction:.0%} of v height"

    for char in "hmnr":
        outline, (left, bottom, right, top) = upright_outline(glyphset, cmap[ord(char)], italic)
        foot = bottom + (top - bottom) * 0.08
        first_probe = int(left) + 2
        assert ink_at(outline, (first_probe, foot)), (filename.name, char)
        stem = next(x - left for x in range(first_probe, int(right)) if not ink_at(outline, (x, foot)))
        # The shoulder should carry a full stroke as it leaves the stem.
        for distance in (1.8, 2.4):
            x = left + distance * stem
            thickness = 4 * sum(ink_at(outline, (x, y)) for y in range(int(bottom), int(top), 4))
            assert 0.9 * stem <= thickness <= 1.65 * stem, f"{filename.name}: uneven shoulder in {char}"


def verify(filename, masters, style, weight, italic):
    with TTFont(filename, checkChecksums=2, recalcTimestamp=False) as tt:
        cmap = tt.getBestCmap()
        assert REQUIRED.union(map(ord, EXTRA)) <= cmap.keys()
        weight_name = WEIGHTS[weight // 100 - 1]
        standard = weight in (400, 700)
        legacy_style = style if standard else ("Italic" if italic else "Regular")
        assert tt["name"].getDebugName(1) == ("Clear Coast" if standard else "Clear Coast " + weight_name)
        assert tt["name"].getDebugName(2) == legacy_style
        assert tt["name"].getDebugName(16) == "Clear Coast"
        assert tt["name"].getDebugName(17) == style
        psname = "ClearCoast-" + style.replace(" ", "")
        assert tt["name"].getDebugName(4) == "Clear Coast " + style
        assert tt["name"].getDebugName(6) == psname
        bold = weight == 700
        assert tt["OS/2"].usWeightClass == weight
        assert tt["OS/2"].fsSelection == (
            0x80 | (0x20 if bold else 0) | int(italic) | (0x40 if legacy_style == "Regular" else 0)
        )
        assert tt["head"].macStyle == int(bold) | (2 if italic else 0)
        assert tt["post"].italicAngle == (-10 if italic else 0)
        rise = tt["hhea"].caretSlopeRise
        assert abs(tt["hhea"].caretSlopeRun / rise - tan(radians(10 if italic else 0))) < 0.001
        if "CFF " in tt:
            cff = tt["CFF "].cff
            assert cff.fontNames == [psname]
            assert cff[psname].ItalicAngle == tt["post"].italicAngle
            assert cff[psname].Weight == weight_name
        assert {"GDEF", "GSUB", "GPOS"} <= set(tt.keys())
        for ch, advance in masters.items():
            compiled_width = tt["hmtx"][cmap[ord(ch)]][0]
            delta = compiled_width - round(7 * advance)
            assert (delta > 0) - (delta < 0) == (weight > 400) - (weight < 400), (style, ch)
        digit_widths = {tt["hmtx"][cmap[ord(c)]][0] for c in "0123456789 "}
        assert len(digit_widths) == 1
        glyphset = tt.getGlyphSet()
        for c, gid in cmap.items():
            pen = BoundsPen(glyphset)
            glyphset[gid].draw(pen)
            if not chr(c).isspace() and c != 0x200B:
                assert pen.bounds is not None, f"Missing ink U+{c:04X}"
            if ud.combining(chr(c)):
                assert tt["hmtx"][gid][0] == 0
        # Keep small counters open and adjacent marks separate even at the extremes.
        contours_by_char = {
            "ð": 2, "Ĳ": 2, "g": 3, "0": 3, "e": 2, "8": 3, "“": 2, "″": 2,
            "⁄": 1, "%": 5, "ą": 2, "į": 2, "Ų": 1, "ţ": 1, "đ": 2,
        }
        if weight <= 200:
            verify_light_joins(glyphset, cmap, italic, filename)
            contours_by_char.update({
                "6": 2, "9": 2, "@": 2, "G": 1, "§": 2, "a": 2, "b": 2, "d": 2,
                "p": 2, "q": 2, "r": 1, "v": 1, "w": 1, "ℓ": 2,
            })
        for ch, contours in contours_by_char.items():
            recording = RecordingPen()
            glyphset[cmap[ord(ch)]].draw(recording)
            assert sum(op == "moveTo" for op, _ in recording.value) == contours, (style, ch)
        n_area = AreaPen(glyphset)
        glyphset[cmap[ord("n")]].draw(n_area)
        for axis in ["usWinAscent", "usWinDescent"]:
            assert getattr(tt["OS/2"], axis) > 0
        assert tt["head"].yMax <= tt["OS/2"].usWinAscent
        assert -tt["head"].yMin <= tt["OS/2"].usWinDescent
        # HarfBuzz shapes SFNT data. Decode WOFF2 before passing it on.
        tt.flavor = None
        data = BytesIO()
        tt.save(data)
    font = hb.Font(hb.Face(data.getvalue()))
    for word in SAMPLES:
        native, decomposed = shape(font, word), shape(font, ud.normalize("NFD", word))
        assert native == decomposed and all(gid for gid, *_ in native), word
    for c in cmap:
        word = chr(c)
        assert shape(font, word) == shape(font, ud.normalize("NFD", word)), f"U+{c:04X}"
    for word in ["Av", "Ta", "Té", "Yo"]:
        on = sum(item[1] for item in shape(font, word))
        off = sum(item[1] for item in shape(font, word, {"kern": False}))
        assert on < off, word
    # These sequences have no precomposed character; exercise GPOS directly.
    for word in ["q\u0301", "q\u0323", "q\u0301\u0308", "j\u0304", "g\u0304"]:
        run = shape(font, word)
        assert len(run) == len(word) and all(row[0] for row in run)
        assert all(row[1] == 0 and (row[3] or row[4]) for row in run[1:]), word
    stack = shape(font, "q\u0301\u0308")
    assert stack[2][4] > stack[1][4], "Top marks must stack upwards"
    return cmap, [shape(font, word) for word in SAMPLES], abs(n_area.value), shape(font, "q\u0301\u0308")


if __name__ == "__main__":
    defs = ET.parse(ROOT / "drawings.svg").getroot().find("{*}defs")
    masters = {g.attrib["data-char"]: float(g.attrib["data-advance"]) for g in defs}
    faces = {}
    with ZipFile(FONT_DIR / "ClearCoast-Desktop.zip") as archive:
        assert len(archive.namelist()) == len(STYLES)
        for label, weight, italic in STYLES:
            prefix = FONT_DIR / ("ClearCoast-" + label.replace(" ", ""))
            results = [
                verify(prefix.with_suffix(ext), masters, label, weight, italic)
                for ext in [".ttf", ".otf", ".woff2"]
            ]
            assert archive.read(prefix.name + ".ttf") == prefix.with_suffix(".ttf").read_bytes()
            cmap, shaped, ink, accents = results[0]
            for other_cmap, other_shaped, other_ink, other_accents in results[1:]:
                assert (other_cmap, other_shaped, other_accents) == (cmap, shaped, accents)
                assert abs(other_ink / ink - 1) < 0.01
            faces[label] = (cmap, ink, accents)
    regular_map = faces["Regular"][0]
    assert len(regular_map) == 474
    assert all(face[0] == regular_map for face in faces.values())
    for name in WEIGHTS:
        _, flat_ink, flat_marks = faces[name]
        _, slanted_ink, slanted_marks = faces["Italic" if name == "Regular" else name + " Italic"]
        # Grid rounding can shift either stem of n by one font unit across its x-height.
        assert abs(slanted_ink - flat_ink) < max(flat_ink * 0.01, 2 * 553), name
        for old, new in zip(flat_marks[1:], slanted_marks[1:]):
            assert new[4] == old[4]
            assert abs(new[3] - old[3] - old[4] * tan(radians(10))) <= 2
    for italic in (False, True):
        areas = [faces[label][1] for label, _, lean in STYLES if italic == lean]
        assert all(b > a * 1.04 for a, b in zip(areas, areas[1:])), areas
        assert areas[6] > areas[3] * 1.25

    css = (FONT_DIR / "clear-coast.css").read_text(encoding="utf-8")
    rules = re.findall(r"@font-face\s*\{([^}]+)\}", css)
    assert len(rules) == len(STYLES)
    for label, weight, italic in STYLES:
        url = f'url("./ClearCoast-{label.replace(" ", "")}.woff2")'
        rule, = [rule for rule in rules if url in rule]
        assert f"font-weight: {weight};" in rule
        assert f"font-style: {'italic' if italic else 'normal'};" in rule
    print(f"All {len(STYLES) * 3} fonts passed. Each has 474 characters. "
          "All nine weights increase in ink, and the web styles and desktop archive match.")
