# /// script
# requires-python = ">=3.10"
# dependencies = ["fonttools==4.69.1", "brotli==1.2.1", "uharfbuzz==0.57.0"]
# ///
"""Check exported coverage, contours, metrics, and shaping in each delivered format."""

import unicodedata as ud
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as ET

import uharfbuzz as hb
from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
PREFIX = ROOT / "fonts" / "ClearCoast-Regular"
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


def verify(filename, masters):
    with TTFont(filename, checkChecksums=2, recalcTimestamp=False) as tt:
        cmap = tt.getBestCmap()
        assert REQUIRED.union(map(ord, EXTRA)) <= cmap.keys()
        assert tt["name"].getDebugName(1) == "Clear Coast"
        assert tt["name"].getDebugName(2) == "Regular"
        assert {"GDEF", "GSUB", "GPOS"} <= set(tt.keys())
        for ch, advance in masters.items():
            assert tt["hmtx"][cmap[ord(ch)]][0] == round(7 * advance)
        glyphset = tt.getGlyphSet()
        for c, gid in cmap.items():
            pen = BoundsPen(glyphset)
            glyphset[gid].draw(pen)
            if not chr(c).isspace() and c != 0x200B:
                assert pen.bounds is not None, f"Missing ink U+{c:04X}"
            if ud.combining(chr(c)):
                assert tt["hmtx"][gid][0] == 0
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
    return cmap, [shape(font, word) for word in SAMPLES]


if __name__ == "__main__":
    defs = ET.parse(ROOT / "drawings.svg").getroot().find("{*}defs")
    masters = {g.attrib["data-char"]: float(g.attrib["data-advance"]) for g in defs}
    results = [verify(PREFIX.with_suffix(ext), masters) for ext in [".ttf", ".otf", ".woff2"]]
    assert results[0] == results[1] == results[2]
    print(
        f"Three formats passed: {len(results[0][0])} characters, {len(masters)} proof advances, canonical accents, kerning, and mark positioning."
    )
