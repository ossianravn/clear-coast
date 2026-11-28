# Clear Coast

Clear Coast is a sans serif for everyday reading. This first SVG proof explores how tall the lowercase can feel while letters like **h** and **n** still have distinct silhouettes.

[Open the full-size SVG specimen](clear-coast.svg)

![Clear Coast in display and reading sizes, with similar-looking characters, two height options, and the alphabet.](clear-coast-preview.png)

## What to look at

Read the paragraph on the right at its original size. In the blue strip, compare the bars on capital **I**, the curved foot on lowercase **l**, and the angled top on **1**. The zero carries a dot so it stands apart from capital **O**.

Compare the two drawings of **Haven**. Both use Clear Coast's outlines and spacing. The capital stays the same height. On the left, the short lowercase letters reach 79% of the capital. On the right they reach 75%, the proportion in Lexend's published font. The left version appears throughout the rest of the sheet.

The proof covers A–Z, a–z, all ten digits, and six punctuation marks. The next decision is which lowercase height to carry into the font.

## Drawings

Each character in [drawings.svg](drawings.svg) has an outline and an advance, the distance to the next character. The capital line is at 0, the top of a flat lowercase letter is at 21, and the baseline is at 100. Rounded letters extend slightly past those lines to look the same height as their flat neighbors.

After editing a drawing, run `python build-specimen.py` to rebuild the standalone SVG. The script uses Python's standard library. To refresh the README image with ImageMagick, run `magick -background none RSVG:clear-coast.svg -strip clear-coast-preview.png`.

The design takes cues from Lexend's spacing and Open Sans's open letter shapes. Clear Coast's outlines were drawn for this project. [Lexend](https://fonts.google.com/specimen/Lexend) · [Open Sans](https://fonts.google.com/specimen/Open+Sans)
