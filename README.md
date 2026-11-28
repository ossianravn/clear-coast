# Clear Coast

Clear Coast is a sans serif for everyday reading. The second SVG proof gives the letters more width and slightly thicker strokes. The short lowercase letters reach 79% of capital height.

[Open the full-size SVG specimen](clear-coast.svg)

![Clear Coast in display and reading sizes, with similar-looking characters, a comparison with the first proof, and the alphabet.](clear-coast-preview.png)

## What to look at

Read the paragraph on the right at its original size. In the blue strip, compare the bars on capital **I**, the curved foot on lowercase **l**, and the angled top on **1**. The zero carries a dot so it stands apart from capital **O**.

Compare **Coastline** in the two proofs. The right-hand version gives the bowls of **C**, **o**, and **a** more room. Both words sit on the same baseline at the same size. The smaller line underneath shows the change at paragraph size.

The proof covers A–Z, a–z, all ten digits, and six punctuation marks.

## Drawings

Each character in [drawings.svg](drawings.svg) has an outline and an advance, the distance to the next character. The capital line is at 0, the top of a flat lowercase letter is at 21, and the baseline is at 100. Rounded letters extend slightly past those lines to look the same height as their flat neighbors.

After editing a drawing, run `python build-specimen.py` to rebuild the standalone SVG. The script uses Python's standard library. It takes the comparison letters from [the first-proof sample](first-proof-sample.svg). To refresh the README image with ImageMagick, run `magick -background none RSVG:clear-coast.svg -strip clear-coast-preview.png`.

The design takes cues from Lexend's spacing and Open Sans's open letter shapes. Clear Coast's outlines were drawn for this project. [Lexend](https://fonts.google.com/specimen/Lexend) · [Open Sans](https://fonts.google.com/specimen/Open+Sans)
