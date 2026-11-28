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


def line(parent, glyphs, text, x, baseline, scale, color=INK):
    run, width = settings(text, glyphs)
    group = element(parent, "g", transform=f"translate({x} {baseline}) scale({scale:g})",
                    fill=color, fill_rule="evenodd", role="img", aria_label=text)
    element(group, "title").text = text
    for _, name, offset in run:
        use = element(group, "use", transform=f"translate({offset} -100)")
        use.set(f"{{{XLINK}}}href", "#" + name)
    return width * scale


def drawings(filename):
    drawing = ET.parse(ROOT / filename).getroot()
    defs = drawing.find(f"{{{SVG}}}defs")
    glyphs = {node.attrib["data-char"]: (node.attrib["id"], int(node.attrib["data-advance"]))
              for node in defs}
    return defs, glyphs


def build():
    defs, glyphs = drawings("drawings.svg")
    first_defs, first_glyphs = drawings("first-proof-sample.svg")
    second_defs, second_glyphs = drawings("second-proof-sample.svg")
    page = ET.Element(f"{{{SVG}}}svg", {"width": "1184", "height": "1296", "viewBox": "0 0 1184 1296",
                          "role": "img", "aria-labelledby": "proof-title proof-desc", "lang": "en"})
    element(page, "title", id="proof-title").text = "Clear Coast. Regular, third drawing proof."
    element(page, "desc", id="proof-desc").text = (
        "Original letter drawings shown at display and reading sizes. Includes similar shapes, "
        "a comparison of the three drawings, and the complete set of letters, figures and punctuation drawn so far.")
    defs.extend(first_defs)
    defs.extend(second_defs)
    page.append(defs)
    element(page, "rect", width=1184, height=1296, fill=PAPER)

    # Header and title
    label(page, 56, 47, "LETTERFORM STUDY")
    caption(page, 1128, 47, "Regular  /  Third proof", size=16, text_anchor="end")
    guide(page, 56, 65, 1128, 65)
    _, title_width = settings("Clear Coast", glyphs)
    line(page, glyphs, "Clear Coast", 50, 253, 1074 / title_width)
    guide(page, 56, 294, 1128, 294)

    # Two everyday reading sizes alongside a short display passage
    label(page, 56, 333, "DISPLAY")
    line(page, glyphs, "A path follows the shore.", 54, 404, .34)
    line(page, glyphs, "The tide is coming in.", 54, 465, .34)
    guide(page, 664, 322, 664, 497)
    label(page, 698, 333, "READING SIZE")
    for y, words in [(376, "At low tide, the water leaves a line of shells"),
                     (405, "along the sand. Follow it around the bend"),
                     (434, "and the lighthouse comes into view.")]:
        line(page, glyphs, words, 697, y, .14)
    guide(page, 698, 456, 1128, 456)
    line(page, glyphs, "The ferry leaves at 10:15. Meet at pier 4.", 697, 486, .112)

    # Character distinctions
    element(page, "rect", x=0, y=531, width=1184, height=218, fill=BLUE)
    label(page, 56, 569, "SIMILAR SHAPES", "#e4eff1")
    for divider in [307, 549, 878]:
        guide(page, divider, 600, divider, 709, "#56809b")
    details = [(56, "Il1", "Capital I, lowercase l, one"),
               (341, "O0", "Capital O, dotted zero"),
               (583, "rn m", "Two letters, then one"),
               (912, "ag", "Two-storey a and g")]
    for x, sample, note in details:
        line(page, glyphs, sample, x - 2, 662, .64, "#ffffff")
        caption(page, x, 711, note, size=15, color="#f1f5f4")

    # Compare the outlines at a common scale, first at display size and then in text.
    label(page, 56, 803, "DRAWING COMPARISON")
    caption(page, 1128, 803, "Same size and baseline", size=16, text_anchor="end")
    for x, name, source in [(56, "First proof", first_glyphs),
                            (431, "Wider, fuller", second_glyphs),
                            (806, "Current drawing", glyphs)]:
        caption(page, x, 847, name, size=16)
        guide(page, x, 925, x + 322, 925)
        line(page, source, "Coasting", x - 2, 925, .514)
        line(page, source, "Along the coast.", x - 1, 968, .14)
    guide(page, 56, 996, 1128, 996)

    # Every master appears at least once on the proof.
    label(page, 56, 1038, "CHARACTER SET")
    line(page, glyphs, "ABCDEFGHIJKLMNOPQRSTUVWXYZ", 53, 1110, .424)
    line(page, glyphs, "abcdefghijklmnopqrstuvwxyz", 54, 1177, .424)
    line(page, glyphs, "0123456789", 54, 1244, .424)
    guide(page, 457, 1206, 457, 1247)
    line(page, glyphs, ".,:!-?", 489, 1244, .424)

    ET.indent(page, space="  ")
    xml = ET.tostring(page, encoding="unicode")
    (ROOT / "clear-coast.svg").write_bytes((xml + "\n").encode("utf-8"))


if __name__ == "__main__":
    build()
