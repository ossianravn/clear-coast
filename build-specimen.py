"""Lay out the Clear Coast SVG proof. Requires only Python 3."""
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
SVG = "http://www.w3.org/2000/svg"
XLINK = "http://www.w3.org/1999/xlink"
ET.register_namespace("", SVG)
ET.register_namespace("xlink", XLINK)

PAPER = "#faf9f4"
INK = "#172f40"
BLUE = "#154c74"
MUTED = "#496071"
RULE = "#c4cfd0"
PALE = "#e1edf0"
# Optical spacing adjustments, in drawing units. Ordinary text uses the side
# spaces in drawings.svg. Resolve diagonals and overhangs pair by pair.
KERN = {"Av": -5, "Aw": -4, "Ay": -5, "Ta": -6, "Te": -6, "Th": -1,
        "Ti": -2, "To": -6, "Tr": -4, "Tu": -4, "Va": -5, "Wa": -4,
        "Yo": -6, "at": -1, "fe": -1, "fo": -1, "rt": -1, "st": -1,
        "ve": -2, "vo": -2, "we": -1, "yo": -2}


def element(parent, tag, **attrs):
    return ET.SubElement(parent, f"{{{SVG}}}{tag}",
                         {key.replace("_", "-"): str(value) for key, value in attrs.items()})


def guide(parent, x1, y1, x2, y2, color=RULE):
    return element(parent, "line", x1=x1, y1=y1, x2=x2, y2=y2, stroke=color, stroke_width=1)


def caption(parent, x, y, words, size=16, color=MUTED, **attrs):
    element(parent, "text", x=x, y=y, font_size=size, fill=color,
            font_family="Segoe UI, Arial, sans-serif", **attrs).text = words


def label(parent, x, y, words, color=BLUE, **attrs):
    caption(parent, x, y, words, size=13, color=color,
            font_weight=650, letter_spacing=1.5, **attrs)


def settings(text, glyphs):
    cursor = 0
    placed = []
    previous = ""
    for char in text:
        cursor += KERN.get(previous + char, 0)
        if char == " ":
            cursor += 39
        else:
            name, advance = glyphs[char]
            placed.append((char, name, cursor))
            cursor += advance
        previous = char
    return placed, cursor


def line(parent, glyphs, text, x, baseline, scale, color=INK, lower_ratio=1):
    run, width = settings(text, glyphs)
    group = element(parent, "g", transform=f"translate({x} {baseline}) scale({scale:g})",
                    fill=color, fill_rule="evenodd", role="img", aria_label=text)
    element(group, "title").text = text
    for char, name, offset in run:
        # Only the short lowercase forms in the height comparison are scaled.
        # The master's y=100 baseline stays at zero in the placed line.
        ratio = lower_ratio if char.islower() else 1
        transform = f"translate({offset} {-100 * ratio:g})"
        if ratio != 1:
            transform += f" scale(1 {ratio:.8f})"
        use = element(group, "use", transform=transform)
        use.set(f"{{{XLINK}}}href", "#" + name)
    return width * scale


def build():
    drawing = ET.parse(ROOT / "drawings.svg").getroot()
    defs = drawing.find(f"{{{SVG}}}defs")
    glyphs = {node.attrib["data-char"]: (node.attrib["id"], int(node.attrib["data-advance"]))
              for node in defs}
    page = ET.Element(f"{{{SVG}}}svg", {"width": "1120", "height": "1296", "viewBox": "0 0 1120 1296",
                          "role": "img", "aria-labelledby": "proof-title proof-desc", "lang": "en"})
    element(page, "title", id="proof-title").text = "Clear Coast. Regular, first drawing proof."
    element(page, "desc", id="proof-desc").text = (
        "Original letter drawings shown at display and reading sizes. Includes similar shapes, "
        "two lowercase heights, and the complete set of letters, figures and punctuation drawn so far.")
    page.append(defs)
    element(page, "rect", width=1120, height=1296, fill=PAPER)

    # Header and title
    label(page, 56, 47, "LETTERFORM STUDY")
    caption(page, 1064, 47, "Regular  /  First proof", size=16, text_anchor="end")
    guide(page, 56, 65, 1064, 65)
    _, title_width = settings("Clear Coast", glyphs)
    line(page, glyphs, "Clear Coast", 50, 253, 1010 / title_width)
    guide(page, 56, 294, 1064, 294)

    # Two everyday reading sizes alongside a short display passage
    label(page, 56, 333, "DISPLAY")
    line(page, glyphs, "A path follows the shore.", 54, 404, .34)
    line(page, glyphs, "The tide is coming in.", 54, 465, .34)
    guide(page, 626, 322, 626, 497)
    label(page, 660, 333, "READING SIZE")
    for y, words in [(376, "At low tide, the water leaves a line of shells"),
                     (405, "along the sand. Follow it around the bend"),
                     (434, "and the lighthouse comes into view.")]:
        line(page, glyphs, words, 659, y, .14)
    guide(page, 660, 456, 1064, 456)
    line(page, glyphs, "The ferry leaves at 10:15. Meet at pier 4.", 659, 486, .112)

    # Character distinctions
    element(page, "rect", x=0, y=531, width=1120, height=218, fill=BLUE)
    label(page, 56, 569, "SIMILAR SHAPES", "#e4eff1")
    for divider in [285, 505, 817]:
        guide(page, divider, 600, divider, 709, "#56809b")
    details = [(56, "Il1", "Capital I, lowercase l, one"),
               (319, "O0", "Capital O, dotted zero"),
               (541, "rn m", "Two letters, then one"),
               (852, "ag", "Two-storey a, open-tail g")]
    for x, sample, note in details:
        line(page, glyphs, sample, x - 2, 662, .64, "#ffffff")
        caption(page, x, 711, note, size=15, color="#f1f5f4")

    # Same capitals, line spacing, and advances in both height studies.
    label(page, 56, 803, "LOWERCASE HEIGHT")
    caption(page, 1064, 803, "Same capital height and letter spacing", size=16, text_anchor="end")
    for x, name, ratio in [(56, "Drawn at 79% of the capital height", 1),
                           (582, "Comparison at 75%", 75 / 79)]:
        baseline = 923
        cap = 70
        guide(page, x, baseline - cap, x + 470, baseline - cap)
        guide(page, x, baseline - cap * .79 * ratio, x + 470, baseline - cap * .79 * ratio, "#d4dddf")
        guide(page, x, baseline, x + 470, baseline)
        line(page, glyphs, "Haven", x + 6, baseline, cap / 100, lower_ratio=ratio)
        caption(page, x, 958, name, size=16)
    guide(page, 56, 996, 1064, 996)

    # Every master appears at least once on the proof.
    label(page, 56, 1038, "CHARACTER SET")
    line(page, glyphs, "ABCDEFGHIJKLMNOPQRSTUVWXYZ", 53, 1110, .424)
    line(page, glyphs, "abcdefghijklmnopqrstuvwxyz", 54, 1177, .424)
    line(page, glyphs, "0123456789", 54, 1244, .424)
    guide(page, 430, 1206, 430, 1247)
    line(page, glyphs, ".,:!-?", 462, 1244, .424)

    ET.indent(page, space="  ")
    xml = ET.tostring(page, encoding="unicode")
    (ROOT / "clear-coast.svg").write_bytes((xml + "\n").encode("utf-8"))


if __name__ == "__main__":
    build()
