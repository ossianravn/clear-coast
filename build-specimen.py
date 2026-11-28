"""Lay out the Clear Coast SVG proof. Requires only Python 3."""
from pathlib import Path
from struct import unpack_from
import xml.etree.ElementTree as ET

from fontbuild.spacing import KERN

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


def decoration_examples(page, defs, glyphs):
    # This proof uses filled outlines, so SVG text-decoration cannot act on
    # the letters. Read the suggested line positions from the released face.
    font = (ROOT / "fonts" / "ClearCoast-Regular.ttf").read_bytes()
    table_count = unpack_from(">H", font, 4)[0]
    offsets = {}
    for index in range(table_count):
        tag, _, offset, _ = unpack_from(">4sIII", font, 12 + 16 * index)
        offsets[tag] = offset
    underline_y, underline_size = unpack_from(">hh", font, offsets[b"post"] + 8)
    strike_size, strike_y = unpack_from(">hh", font, offsets[b"OS/2"] + 26)
    cap_height = unpack_from(">h", font, offsets[b"OS/2"] + 88)[0]
    scale, baseline = .34, 1422
    font_unit = 100 * scale / cap_height

    guide(page, 56, 1287, 1128, 1287)
    label(page, 56, 1327, "TEXT DECORATION")
    for x, title, position, thickness in [(56, "Underline", underline_y, underline_size),
                                          (622, "Strikethrough", strike_y, strike_size)]:
        caption(page, x, 1367, title)
        sample = element(page, "g", role="img", aria_label=f"{title}: Sailing by the pier")
        width = line(sample, glyphs, "Sailing by the pier", x, baseline, scale)
        letters = sample[-1]
        rule = element(sample, "rect", x=x, y=baseline-position*font_unit,
                       width=width, height=thickness*font_unit, fill=INK)
        if title == "Underline":
            # Leave a little space around descenders where they meet the rule.
            letters.set("id", "underlined-letters")
            mask = element(defs, "mask", id="underline-gaps", maskUnits="userSpaceOnUse",
                           x=x, y=baseline-55, width=width, height=85)
            element(mask, "rect", x=x, y=baseline-55, width=width, height=85, fill="white")
            halo = element(mask, "use", stroke="black", stroke_width=9, stroke_linejoin="round")
            halo.set(f"{{{XLINK}}}href", "#underlined-letters")
            rule.set("mask", "url(#underline-gaps)")
            sample.remove(rule)
            sample.insert(0, rule)


def build():
    defs, glyphs = drawings("drawings.svg")
    first_defs, first_glyphs = drawings("first-proof-sample.svg")
    second_defs, second_glyphs = drawings("second-proof-sample.svg")
    page = ET.Element(f"{{{SVG}}}svg", {"width": "1184", "height": "1474", "viewBox": "0 0 1184 1474",
                          "role": "img", "aria-labelledby": "proof-title proof-desc", "lang": "en"})
    element(page, "title", id="proof-title").text = "Clear Coast. Regular, third drawing proof."
    element(page, "desc", id="proof-desc").text = (
        "Original letter drawings shown at display and reading sizes. Includes similar shapes, "
        "a comparison of the three drawings, the character set, and examples of underline and strikethrough.")
    defs.extend(first_defs)
    defs.extend(second_defs)
    page.append(defs)
    element(page, "rect", width=1184, height=1474, fill=PAPER)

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

    decoration_examples(page, defs, glyphs)

    ET.indent(page, space="  ")
    xml = ET.tostring(page, encoding="unicode")
    (ROOT / "clear-coast.svg").write_bytes((xml + "\n").encode("utf-8"))


if __name__ == "__main__":
    build()
