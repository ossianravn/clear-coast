# /// script
# requires-python = ">=3.10"
# dependencies = ["fonttools==4.69.1", "brotli==1.2.1", "uharfbuzz==0.57.0"]
# ///
"""Check exported coverage, contours, metrics, and shaping in each delivered format."""

import unicodedata as ud
from io import BytesIO
from math import radians, tan
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import uharfbuzz as hb
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
FONT_DIR = ROOT / "fonts"
STYLES = [("Regular", 400, False), ("Bold", 700, False), ("Italic", 400, True), ("Bold Italic", 700, True)]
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


def verify(filename, masters, style, weight, italic):
    with TTFont(filename, checkChecksums=2, recalcTimestamp=False) as tt:
        cmap = tt.getBestCmap()
        assert REQUIRED.union(map(ord, EXTRA)) <= cmap.keys()
        assert tt["name"].getDebugName(1) == "Clear Coast"
        assert tt["name"].getDebugName(2) == style
        psname = "ClearCoast-" + style.replace(" ", "")
        assert tt["name"].getDebugName(4) == "Clear Coast " + style
        assert tt["name"].getDebugName(6) == psname
        bold = weight == 700
        assert tt["OS/2"].usWeightClass == weight
        assert tt["OS/2"].fsSelection == (
            0x80 | (0x20 if bold else 0) | int(italic) | (0x40 if style == "Regular" else 0)
        )
        assert tt["head"].macStyle == int(bold) | (2 if italic else 0)
        assert tt["post"].italicAngle == (-10 if italic else 0)
        rise = tt["hhea"].caretSlopeRise
        assert abs(tt["hhea"].caretSlopeRun / rise - tan(radians(10 if italic else 0))) < 0.001
        if "CFF " in tt:
            cff = tt["CFF "].cff
            assert cff.fontNames == [psname]
            assert cff[psname].ItalicAngle == tt["post"].italicAngle
            assert cff[psname].Weight == ("Bold" if bold else "Regular")
        assert {"GDEF", "GSUB", "GPOS"} <= set(tt.keys())
        for ch, advance in masters.items():
            compiled_width = tt["hmtx"][cmap[ord(ch)]][0]
            if bold:
                assert compiled_width > round(7 * advance)
            else:
                assert compiled_width == round(7 * advance)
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
        # Eth keeps a single counter and IJ keeps two separate letters at bold weight.
        for ch, contours in {"ð": 2, "Ĳ": 2, "g": 3, "0": 3}.items():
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
        assert len(archive.namelist()) == 4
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
    for upright, leaning in [("Regular", "Italic"), ("Bold", "Bold Italic")]:
        _, flat_ink, flat_marks = faces[upright]
        _, slanted_ink, slanted_marks = faces[leaning]
        assert abs(slanted_ink / flat_ink - 1) < 0.01
        for old, new in zip(flat_marks[1:], slanted_marks[1:]):
            assert new[4] == old[4]
            assert abs(new[3] - old[3] - old[4] * tan(radians(10))) <= 2
    for normal, heavy in [("Regular", "Bold"), ("Italic", "Bold Italic")]:
        assert faces[heavy][1] > faces[normal][1] * 1.25
    print(
        "All 12 fonts passed: identical 474-character coverage, style linking, shaping, weights, and slanted accent positioning. Desktop archive matches the four TTFs."
    )
