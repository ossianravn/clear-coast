"""Draw the light faces' joins in the same coordinate space as the SVG masters."""

import pathops
from .geometry import cut, oval, path, place, rect, stroke, union


def arch(left, right, top, width):
    span = right - left
    crest = left + 0.60 * span
    return stroke(
        f"M{left} 40 C{left + 0.12 * span} 30 {left + 0.32 * span} {top} {crest} {top} "
        f"C{left + 0.88 * span} {top} {right} 32 {right} 49 V100",
        width,
    )


def bowl(left, right, width, top, bottom):
    stem = left + width
    crest = left + 0.59 * (right - left)
    upper = 19.5
    lower = 101.5
    cap = width * 0.87
    inner_left = stem - width * 0.13
    outer = path(
        f"M{left} {top} H{stem} V33 "
        f"C{stem + 8} 24 {crest - 12} {upper} {crest} {upper} "
        f"C{crest + 18} {upper} {right} 35 {right} 60.5 "
        f"C{right} 86 {crest + 18} {lower} {crest} {lower} "
        f"C{crest - 13} {lower} {stem + 8} 97 {stem} 88 V{bottom} H{left} Z"
    )
    counter = path(
        f"M{inner_left} 60.5 "
        f"C{inner_left} 40 {stem + 9} {upper + cap} {crest} {upper + cap} "
        f"C{crest + 16} {upper + cap} {right - width} 38 {right - width} 60.5 "
        f"C{right - width} 82 {crest + 16} {lower - cap} {crest} {lower - cap} "
        f"C{stem + 8} {lower - cap} {inner_left} 81 {inner_left} 60.5 Z"
    )
    return cut(outer, counter)


def letter_a(growth, width, italic):
    right_edge = 69 if italic else 70.7
    right = right_edge + growth - width / 2
    crest = 40.5 + growth / 2
    upper = 19.5 + width / 2
    bowl_width = width * 0.9
    lower = 101.5 - bowl_width / 2
    lower_crest = 31.0 + growth / 2
    tail = "V100"
    bowl_end = 83
    if italic:
        foot = 100.8 - width / 2
        tail = f"V82 C{right} 93 {right + 4} {foot} {79.5 + growth} {foot - 0.7}"
        bowl_end = 81
    return union(
        stroke(
            f"M{11.8 + growth / 4} 41 C15 29 {crest - 12} {upper} {crest} {upper} "
            f"C{crest + 14} {upper} {right} 31 {right} 46 {tail}",
            width,
        ),
        stroke(
            f"M{right} 57 H{37.0 + growth / 2} C19 57 {4.5 + bowl_width / 2} 65 {4.5 + bowl_width / 2} 78 "
            f"C{4.5 + bowl_width / 2} 91 {lower_crest - 12} {lower} {lower_crest} {lower} "
            f"C{lower_crest + 12} {lower} {right - 7} 92 {right} {bowl_end}",
            bowl_width,
        ),
    )


def letter_g(growth, width):
    center = 38.5 + growth / 2
    loop_width = width * 0.89
    right = 77.8 + growth - loop_width / 2
    left = 5.8 + loop_width / 2
    top_bowl_width = (70.2 + growth - 6.8) / 2
    top_bowl_height = 24.0
    upper = cut(
        oval(center, 43.5, top_bowl_width, top_bowl_height),
        oval(center, 43.5, top_bowl_width - width, top_bowl_height - width * 0.88),
    )
    lower = stroke(
        f"M{center - 10} 88 C{center - 23} 90 {left} 98 {left} 107 "
        f"C{left} 120 {center - 12} {129 - loop_width / 2} {center + 2} {129 - loop_width / 2} "
        f"C{center + 18} {129 - loop_width / 2} {right} 119 {right} 106 "
        f"C{right} 93 {center + 16} 89 {center - 10} 88 Z",
        loop_width,
    )
    link = stroke(f"M{center - 13} 64 C{center - 17} 70 {center - 22} 74 {center - 22} 79 "
                  f"C{center - 22} 85 {center - 12} 87 {center - 5} 88", width * 0.84)
    ear = rect(center + 12, 21, 78.0 + growth - center - 12, width * 0.88)
    return union(upper, lower, link, ear)


def trimmed_stroke(data, width, top, bottom=100):
    return pathops.op(stroke(data, width), rect(-20, top, 180, bottom - top), pathops.PathOp.INTERSECTION)


def letter_k(left, right, top, x_height, width):
    start = left + width / 2
    half_height = (100 - x_height) / 2
    join = x_height + half_height * 1.1
    arm_end = right - width * 0.9
    arm_slope = (arm_end - start) / (join - x_height)
    fork = start + (arm_end - start) * 0.44
    fork_y = join - (join - x_height) * 0.44
    foot = right - width * 0.6
    leg_slope = (foot - fork) / (100 - fork_y)
    return union(
        rect(left, top, width, 100 - top),
        trimmed_stroke(f"M{start} {join} L{arm_end + 6 * arm_slope} {x_height - 6}", width, x_height),
        trimmed_stroke(f"M{fork} {fork_y} L{foot + 6 * leg_slope} 106", width, x_height),
    )


def capital_g(growth, width):
    left = 4.5 + width / 2
    right = 97.1 + growth - width / 2
    crest = 54.5 + growth / 2
    top = -1.5 + width / 2
    bottom = 101.5 - width / 2
    curve = stroke(
        f"M{right - 1} 34 C{right - 10} 11 {crest + 19} {top} {crest} {top} "
        f"C{crest - 27} {top} {left} 22 {left} 50.5 "
        f"C{left} 79 {crest - 25} {bottom} {crest} {bottom} "
        f"C{crest + 22} {bottom} {right} 83 {right} 65",
        width,
    )
    return union(
        cut(curve, rect(right - 21, 28.8, 30, 20)),
        rect(right - width / 2, 54.5, width, 45.5),
        rect(55.3 + growth / 2, 54.5, right + width / 2 - (55.3 + growth / 2), width * 0.87),
    )


def digit_six(growth, width):
    left = 5.54 + width / 2
    right = 77 + growth - width / 2
    crest = 42 + growth / 2
    top = 36.34 + width / 2
    bottom = 101.5 - width / 2
    return union(
        stroke(
            f"M{left} 69 C{left} 50 {crest - 13} {top} {crest} {top} "
            f"C{crest + 16} {top} {right} 52 {right} 68 "
            f"C{right} 85 {crest + 16} {bottom} {crest} {bottom} "
            f"C{crest - 17} {bottom} {left} 86 {left} 69 Z",
            width,
        ),
        stroke(f"M{left} 69 C{left} 32 {29 + growth / 4} 8 {66.8 + growth} {width / 2}", width),
    )


def section_sign(growth):
    width = 10 + growth
    return place(
        stroke(
            "M62 14 C52 0 21 2 21 18 C21 29 35 34 49 42 "
            "C70 53 69 68 47 79 "
            "M29 31 C10 42 9 58 27 68 L47 79 C71 93 50 114 28 105 C21 103 16 100 13 96",
            width,
        ),
        x=growth / 2,
    )


def at_sign(growth):
    outer_width = 9 + growth
    inner_width = 12 + growth
    return place(
        union(
            stroke(
                "M111 99 C100 109 87 114 68 114 C32 114 8 92 8 58 C8 24 34 0 71 0 "
                "C107 0 132 19 132 49 C132 72 121 86 109 86 C101 86 97 81 98 71 L103 28",
                outer_width,
            ),
            stroke(
                "M101.6 40 C94 32 87 29 77 29 C59 29 46 44 45 62 "
                "C44 78 53 87 66 87 C80 87 91 80 98 71",
                inner_width,
            ),
            stroke("M98 72 L103 28", (outer_width + inner_width) / 2),
        ),
        x=growth / 2,
    )


def light_outlines(growth, dense_growth, italic):
    width = 14.48 + growth
    left = 7.67
    start = left + width / 2
    right = 76.46 + growth
    end = right - width / 2
    top = 19.5 + width / 2
    shoulder = arch(start, end, top, width)
    n = union(rect(left, 21, width, 79), shoulder)
    m_left = 7.55 + width / 2
    m_middle = 64.05 + growth / 2
    m_right = 118.45 + growth - width / 2
    r_tip = 53.4 + growth
    r_top = 19.9 + width / 2
    bowl_right = 80.72 + growth
    bowl_mirror = 85.2 + growth
    b = bowl(left, bowl_right, width, -4, 100)
    d = place(b, x=bowl_mirror, sx=-1)
    p = bowl(left, bowl_right, width, 21, 128)
    u = place(n, x=left + right, y=121, sx=-1, sy=-1)
    h = union(rect(left, -4, width, 104), shoulder)
    k = letter_k(left, 75.09 + growth * 1.36, -4, 21, width)

    # Connect both sides of each diagonal into the adjoining stem.
    capitals_width = 15.0 + growth
    n_left = 9.8 + capitals_width / 2
    n_right = 96.17 + growth - capitals_width / 2
    n_slope = (n_right - n_left) / 100
    m_start = 9.65 + capitals_width / 2
    m_end = 114.25 + growth - capitals_width / 2
    m_center = (m_start + m_end) / 2

    y_right = 76.32 + growth - width
    y_branch = 39.4 + growth / 2
    y_left = 0.87 + width * 0.55

    cap_n = union(
        rect(9.8, 0, capitals_width, 100),
        rect(n_right - capitals_width / 2, 0, capitals_width, 100),
        trimmed_stroke(f"M{n_left - 6 * n_slope} -6 L{n_right + 6 * n_slope} 106", capitals_width, 0),
    )
    bar = width * 0.78
    bar_y = 9.5 - bar / 2
    six = digit_six(growth, capitals_width)
    return {
        "6": six,
        "9": place(six, x=83.07 + growth, y=100, sx=-1, sy=-1),
        "@": at_sign(dense_growth),
        "G": capital_g(growth, capitals_width),
        "§": section_sign(dense_growth),
        "a": letter_a(growth, width, italic),
        "b": b,
        "d": d,
        "g": letter_g(growth, width),
        "h": h,
        "k": letter_k(left, 75.09 + growth * 1.36, -4, 21, width),
        "m": union(rect(7.55, 21, width, 79), arch(m_left, m_middle, top, width), arch(m_middle, m_right, top, width)),
        "n": n,
        "p": p,
        "q": place(p, x=bowl_mirror, sx=-1),
        "r": union(
            rect(left, 21, width, 79),
            stroke(f"M{start} 39 C{start + 8} 27 {r_tip - 16} {r_top} {r_tip - 4} {r_top} H{r_tip}", width),
        ),
        "u": u,
        "y": union(
            trimmed_stroke(f"M{y_left - 2} 16 L{y_branch} 94", width, 21, 129),
            trimmed_stroke(f"M{y_right + 2} 16 L{y_branch - 4} 106 "
                           f"C{y_branch - 10} 123 22 {129 - width / 2} 8 {129 - width / 2}", width, 21, 129),
        ),
        "K": letter_k(9.8, 92.14 + growth * 1.36, 0, 0, capitals_width),
        "M": union(
            rect(9.65, 0, capitals_width, 100),
            rect(m_end - capitals_width / 2, 0, capitals_width, 100),
            trimmed_stroke(f"M{m_start - 3} -6 L{m_center} 85 L{m_end + 3} -6", capitals_width, 0),
        ),
        "N": cap_n,
        "µ": union(u, rect(left, 78, width, 50)),
        "þ": union(p, rect(left, -4, width, 40)),
        "đ": union(d, rect(43, bar_y, 44 + growth, bar)),
        "ħ": union(h, rect(0, bar_y, 46 + growth, bar)),
        "ĸ": cut(k, rect(-2, -8, 83, 29)),
        "ŋ": union(n, stroke(f"M{end} 86 V103 C{end} 119 {end - 8} {129 - width / 2} "
                              f"{end - 21} {129 - width / 2}", width)),
        "Ŋ": union(cap_n, stroke(f"M{n_right} 88 V102 C{n_right} 117 {n_right - 8} {129 - capitals_width / 2} "
                                  f"{n_right - 22} {129 - capitals_width / 2}", capitals_width)),
    }
