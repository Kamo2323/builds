# Credits: direction 4, "One-ink halftone"

## Image used in the hero

**Great Carolina Wren** (Plate 78), John James Audubon, *The Birds of America*, engraved by Robert Havell Jr., London, 1827–38 (this plate about 1830).

- Collection: University of Pittsburgh, Darlington Digital Library copy, via Wikimedia Commons
- File page: https://commons.wikimedia.org/wiki/File:78_Great_Carolina_Wren.jpg
- Download: https://upload.wikimedia.org/wikipedia/commons/f/f9/78_Great_Carolina_Wren.jpg (11184 × 16128 px)
- Licence: public domain (author died 1851; Commons tags it PD-old / PD-US)
- Used: the upper bird (the male, singing) and the tip of the dwarf buckeye it stands on.

Processing, all done here (`scripts/`):

1. `mask.py`: estimate the paper colour, cut the bird and plant out by colour distance from it, keep the large shapes.
2. `halftone.py`: lightness to ink coverage (white ink on the indigo ground), local contrast boost, a 45° round-dot screen at 14 device px (7 CSS px), a 2 px keyline on the cut edge. The iris was burnt in and its ring dodged so the eye survives the screen.
3. `field.py`: the darker sky is the same screen in a deeper indigo, fading down the page.
4. `wedge.py`: the step wedge bottom left is the same screen at 10 to 100 %.

## Product

- `assets/app-home-dark-1600.png`: the real Wren Home screen, with sample data, scaled down, not retouched.
- The dictation popup pill in the headline is rebuilt in HTML from the app's own styles (38 px tall, 116 px wide, 11 level bars, lavender mark) and drawn at 2.4×.
- The logo bird is the Wren app's own logo.

## Fonts

All from Vercel's Geist family, SIL Open Font License 1.1 (`fonts/OFL-Geist.txt`), taken from the `geist` npm package 1.9.2.

- Geist Pixel Square: headline, wordmark, keycaps, strip figures
- Geist Pixel Circle: the word "Talk."
- Geist: sub-line
- Geist Mono: nav, buttons, captions
