"""Outline operations in the approved SVG coordinate system (baseline 100)."""

from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree as ET

import pathops
from fontTools.svgLib.path import parse_path


@dataclass
class Glyph:
    advance: float
    ink: pathops.Path


def path(data):
    outline = pathops.Path()
    parse_path(data, outline.getPen())
    outline.fillType = pathops.FillType.EVEN_ODD
    return pathops.simplify(outline)


def rect(x, y, w, h):
    return path(f"M{x} {y}h{w}v{h}h{-w}Z")


def oval(cx, cy, rx, ry):
    k = 0.55228475
    return path(
        f"M{cx + rx} {cy} "
        f"C{cx + rx} {cy + k * ry} {cx + k * rx} {cy + ry} {cx} {cy + ry} "
        f"C{cx - k * rx} {cy + ry} {cx - rx} {cy + k * ry} {cx - rx} {cy} "
        f"C{cx - rx} {cy - k * ry} {cx - k * rx} {cy - ry} {cx} {cy - ry} "
        f"C{cx + k * rx} {cy - ry} {cx + rx} {cy - k * ry} {cx + rx} {cy}Z"
    )


def stroke(data, width):
    outline = pathops.Path()
    parse_path(data, outline.getPen())
    outline.stroke(width, pathops.LineCap.BUTT_CAP, pathops.LineJoin.ROUND_JOIN, 4)
    outline.convertConicsToQuads(0.03)
    return pathops.simplify(outline)


def place(ink, x=0, y=0, sx=1, sy=1):
    return ink.transform(sx, 0, 0, sy, x, y)


def union(*parts):
    result = pathops.Path()
    for part in parts:
        result = pathops.op(result, part, pathops.PathOp.UNION)
    return result


def cut(ink, tool):
    return pathops.op(ink, tool, pathops.PathOp.DIFFERENCE)


def read_masters(filename: Path):
    root = ET.parse(filename).getroot()
    defs = root.find("{*}defs")
    ids = {g.get("id"): g for g in defs}

    def draw(node):
        tag = node.tag.split("}")[-1]
        if tag == "path":
            return path(node.attrib["d"])
        if tag == "circle":
            x, y, r = (float(node.attrib[a]) for a in ("cx", "cy", "r"))
            return oval(x, y, r, r)
        if tag == "use":
            ref = node.attrib["{http://www.w3.org/1999/xlink}href"][1:]
            return place(draw(ids[ref]), float(node.get("x", 0)), float(node.get("y", 0)))
        if tag == "g":
            return union(*(draw(child) for child in node))
        raise ValueError(f"Unsupported SVG element {tag}")

    return {g.attrib["data-char"]: Glyph(float(g.attrib["data-advance"]), draw(g)) for g in defs}
