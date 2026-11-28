# Clear Coast

Clear Coast Regular is a sans serif for everyday reading. It has tall lowercase letters, a two-loop **g**, a curved foot on **l**, and a dotted zero.

## Get the font

[Download the desktop font (TTF)](https://raw.githubusercontent.com/ossianravn/clear-coast/main/fonts/ClearCoast-Regular.ttf) · [OpenType desktop version (OTF)](https://raw.githubusercontent.com/ossianravn/clear-coast/main/fonts/ClearCoast-Regular.otf) · [Webfont (WOFF2)](https://raw.githubusercontent.com/ossianravn/clear-coast/main/fonts/ClearCoast-Regular.woff2)

For Windows or macOS, open either desktop file, choose **Install**, then select **Clear Coast** in your app. Both desktop formats contain the same Regular design.

![Clear Coast Regular rendering Danish, French, Polish, German, Icelandic, Romanian and Turkish text, with currencies and fractions.](clear-coast-font-preview.png)

## Characters

Version 1.000 covers 474 Unicode characters. It includes all printable ASCII, the printable Latin-1 Supplement, the full Latin Extended-A block, and additional letters such as **Șș Țț ẞ**. Danish **ÆØÅ æøå**, Icelandic **Ðð Þþ**, German **ß**, French **Œœ**, and Polish **Łł** have their own drawings. Accents work with both precomposed letters and separately typed combining marks.

The font includes curly quotes, guillemets, apostrophes, dashes, ellipses, bullets, tabular digits, common fractions, arrows, and currency signs such as **€ £ ¥ ₹ ₩ ₺ ₽**. Its alphabet is Latin.

## Use on a website

Save the WOFF2 file in your site's `fonts` folder, then add this rule to your stylesheet. The URL is relative to that stylesheet.

```css
@font-face {
  font-family: "Clear Coast";
  src: url("./fonts/ClearCoast-Regular.woff2") format("woff2");
  font-weight: 400;
  font-style: normal;
  font-display: swap;
}

body {
  font-family: "Clear Coast", sans-serif;
}
```

## Approved SVG design

The short lowercase letters reach 79% of capital height. [Open the full-size design proof](clear-coast.svg).

Read the paragraph on the right at its original size. In the blue strip, compare the bars on capital **I**, the curved foot on lowercase **l**, and the angled top on **1**. The zero carries a dot so it stands apart from capital **O**.

Read **Coasting** across the three drawings. The middle and right samples have the same letter spacing and stroke weight. In the right sample, the **C** has horizontal ends, the **t** finishes with a flat foot, and the **g** has two loops. The line below each word shows the same details at paragraph size.

The SVG review sheet shows the original 68 drawings. The font adds accented letters and symbols in the same style.

## Build and check the font

Run `uv run build-font.py` to regenerate all three files in `fonts/`. The script declares its dependencies. Run `uv run tests/check-fonts.py` to check character coverage, drawing widths, accent positioning, and kerning in each exported file.

## Drawings

Each character in [drawings.svg](drawings.svg) has an outline and an advance, the distance to the next character. The capital line is at 0, the top of a flat lowercase letter is at 21, and the baseline is at 100. Rounded letters extend slightly past those lines to look the same height as their flat neighbors.

After editing a drawing, run `python build-specimen.py` to rebuild the standalone SVG. The script uses Python's standard library. The comparison uses saved letters from the [first proof](first-proof-sample.svg) and [second proof](second-proof-sample.svg). To refresh the README image with ImageMagick, run `magick -background none RSVG:clear-coast.svg -strip clear-coast-preview.png`.

The design takes cues from Lexend's spacing, Open Sans's open letter shapes, and the curves and stroke endings of DM Sans. Clear Coast's outlines were drawn for this project. [Lexend](https://fonts.google.com/specimen/Lexend) · [Open Sans](https://fonts.google.com/specimen/Open+Sans) · [DM Sans](https://fonts.google.com/specimen/DM+Sans)
