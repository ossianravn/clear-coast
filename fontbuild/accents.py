"""Diacritics, accent attachment points, and precomposed European letters."""

import unicodedata as ud

from .geometry import Glyph, cut, oval, path, place, rect, stroke, union
from .styles import add_weight

TOP = "\u0300\u0301\u0302\u0303\u0304\u0306\u0307\u0308\u030a\u030b\u030c"
BOTTOM = "\u0323\u0326\u0327\u0328"
MARKS = TOP + BOTTOM


def accent_shapes():
    ring = cut(oval(0, -17, 13, 13), oval(0, -17, 6.4, 6.4))
    return dict(
        zip(
            MARKS,
            [
                path("M-21 -28H-7L6 -7H-3Z"),
                path("M7 -28H21L3 -7H-6Z"),
                path("M-22 -7L-6 -27H6L22 -7H10L0 -19L-10 -7Z"),
                stroke("M-21 -10C-7 -32 5 -1 21 -22", 7),
                rect(-20, -18, 40, 7.5),
                stroke("M-18 -25C-16 -7 16 -7 18 -25", 7.5),
                oval(0, -14, 6.8, 6.8),
                union(oval(-13, -14, 6.8, 6.8), oval(13, -14, 6.8, 6.8)),
                ring,
                path("M-6 -28H5L-9 -7H-17Z M12 -28H23L8 -7H0Z"),
                path("M-22 -26H-10L0 -14L10 -26H22L6 -6H-6Z"),
                oval(0, 14, 6.8, 6.8),
                path("M-1 6H11L1 28H-7Z"),
                path(
                    "M-3 -2H7L3 5C12 6 16 10 16 16C16 25 6 30 -10 27L-8 20C2 22 6 20 6 16C6 13 2 11 -5 12L-7 8Z"
                ),
                path(
                    "M-1 -2H9C0 6 -4 11 -4 16C-4 21 1 22 9 19L12 25C-1 32 -15 28 -15 17C-15 10 -10 4 -1 -2Z"
                ),
            ],
        )
    )


def base_anchor(char, glyph, mark):
    x = glyph.advance / 2
    _, top, _, bottom = glyph.ink.bounds
    if mark in TOP:
        if char in "ıȷ":
            x = 15.67 + (glyph.advance - 31) / 2 if char == "ı" else 21.94 + (glyph.advance - 37) / 2
        return x, top
    if mark == "\u0328":
        # Connect the ogonek to the right downstroke or the baseline of the bowl.
        if char in "AaEeIiUuLlŲųįĮ":
            x = {
                "a": 64,
                "A": 85,
                "e": 48,
                "E": 67,
                "i": 18,
                "I": 39,
                "u": 68,
                "U": 65,
                "L": 64,
                "l": 29,
            }.get(char, x)
        else:
            x += glyph.advance * 0.12
        return x, 99
    return x, bottom


def add_accents(g, factor):
    def mark_weight(ink):
        return add_weight(ink, 3 * factor, keep_height=False)

    marks = {ch: mark_weight(ink) for ch, ink in accent_shapes().items()}
    # The cedilla and ogonek must still touch the base after thinning both outlines.
    for mark in "\u0327\u0328":
        marks[mark] = place(marks[mark], y=2 * min(0, factor))
    for mark, ink in marks.items():
        g[mark] = Glyph(0, ink)
    for ch, mark in zip("`´ˆ˜¯˘˙¨˚˝ˇ¸˛", TOP + "\u0327\u0328"):
        ink = marks[mark]
        g[ch] = Glyph(58, place(ink, 29, 21 if mark in TOP else 100))
    g["ˉ"] = g["¯"]
    g["ʼ"] = g["’"]

    # Include the complete Latin Extended-A repertoire plus specific letters
    # used in Romanian, Welsh, Irish, Pinyin and modern European typography.
    repertoire = [
        *range(0xC0, 0x180),
        *range(0x1CD, 0x1DD),
        *range(0x1FA, 0x200),
        *range(0x218, 0x21C),
        *range(0x1E80, 0x1E86),
        *map(ord, "ḂḃḊḋḞḟṀṁṖṗṠṡṪṫỲỳẸẹỌọṢṣṬṭẒẓ"),
    ]
    for cp in repertoire:
        char = chr(cp)
        if char in g:
            continue
        parts = ud.normalize("NFD", char)
        if len(parts) < 2 or parts[0] not in g or any(m not in marks for m in parts[1:]):
            raise ValueError(f"Missing construction for U+{cp:04X} ({char})")
        base = parts[0]
        if base in "ij" and any(m in TOP for m in parts[1:]):
            base = {"i": "ı", "j": "ȷ"}[base]
        glyph = g[base]
        ink = glyph.ink
        advance = glyph.advance
        for mark in parts[1:]:
            if mark == "\u030c" and base in "dltL":
                x = {"d": 86, "l": 31, "t": 38, "L": 37}[base]
                x += 6.2 * factor
                y = 3 if base == "t" else -5
                accent = place(mark_weight(path("M0 0H10L4 21H-3Z")), x, y)
                advance = max(advance, x + 13)
            elif mark == "\u0327" and base in "GgKkLlNnRr":
                if base == "g":
                    accent = place(mark_weight(path("M-7 -7H4L10 -27H3Z")), advance / 2, ink.bounds[1])
                else:
                    x, y = base_anchor(base, Glyph(advance, ink), "\u0326")
                    accent = place(marks["\u0326"], x, y)
            else:
                x, y = base_anchor(base, Glyph(advance, ink), mark)
                accent = place(marks[mark], x, y)
            ink = union(ink, accent)
        g[char] = Glyph(advance, ink)

    for code in [*range(0x20, 0x7F), *range(0xA0, 0x180)]:
        if chr(code) not in g:
            raise ValueError(f"Missing required character U+{code:04X}")
