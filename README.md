# Clear Coast

Clear Coast is a sans serif for everyday reading. The third SVG proof pairs the wider proportions of the second drawing with level stroke endings and a two-loop **g**. The short lowercase letters reach 79% of capital height.

[Open the full-size SVG specimen](clear-coast.svg)

![Clear Coast in display and reading sizes, with similar-looking characters, three stages of the drawings, and the alphabet.](clear-coast-preview.png)

## What to look at

Read the paragraph on the right at its original size. In the blue strip, compare the bars on capital **I**, the curved foot on lowercase **l**, and the angled top on **1**. The zero carries a dot so it stands apart from capital **O**.

Read **Coasting** across the three drawings. The middle and right samples have the same letter spacing and stroke weight. In the right sample, the **C** has horizontal ends, the **t** finishes with a flat foot, and the **g** has two loops. The line below each word shows the same details at paragraph size.

The proof covers A–Z, a–z, all ten digits, and six punctuation marks.

## Drawings

Each character in [drawings.svg](drawings.svg) has an outline and an advance, the distance to the next character. The capital line is at 0, the top of a flat lowercase letter is at 21, and the baseline is at 100. Rounded letters extend slightly past those lines to look the same height as their flat neighbors.

After editing a drawing, run `python build-specimen.py` to rebuild the standalone SVG. The script uses Python's standard library. The comparison uses saved letters from the [first proof](first-proof-sample.svg) and [second proof](second-proof-sample.svg). To refresh the README image with ImageMagick, run `magick -background none RSVG:clear-coast.svg -strip clear-coast-preview.png`.

The design takes cues from Lexend's spacing, Open Sans's open letter shapes, and the curves and stroke endings of DM Sans. Clear Coast's outlines were drawn for this project. [Lexend](https://fonts.google.com/specimen/Lexend) · [Open Sans](https://fonts.google.com/specimen/Open+Sans) · [DM Sans](https://fonts.google.com/specimen/DM+Sans)
