# Credits: "Morning light" hero

Every picture on the page is in `assets/`. The two fonts load from Fontshare.

## Images used in the page

### The painting (full-bleed background, and the poplar layered over the headline)

- Title: Poppy Field (Giverny)
- Artist: Claude Monet
- Year: 1890–91, oil on canvas
- Collection: The Art Institute of Chicago, Mr. and Mrs. W. W. Kimball Collection, reference number 1922.4465
- Museum record: https://www.artic.edu/artworks/4783 (the museum's API marks it `is_public_domain: true`)
- File downloaded from Wikimedia Commons, "Claude Monet - Poppy Field (Giverny) - 1922.4465 - Art Institute of Chicago.jpg", 3000×1953:
  https://upload.wikimedia.org/wikipedia/commons/7/76/Claude_Monet_-_Poppy_Field_%28Giverny%29_-_1922.4465_-_Art_Institute_of_Chicago.jpg
- Licence: public domain (CC0 at the museum, public domain on Commons)
- Local files: `assets/monet.jpg` (graded), `assets/monet-poplar.png` (the poplar cut out of the same file)
- What was changed: cropped, enlarged about 1.27 times, sky blues turned about 9 degrees toward periwinkle and deepened about 15 percent so white type reads on it, saturation and contrast raised a few percent. Made by `src/painting.py`.

### The wren

- Title: Great Carolina Wren, plate 78 of The Birds of America
- Artist: John James Audubon, engraved by Robert Havell Jr.
- Year: 1827–38
- Source: Wikimedia Commons, "78 Great Carolina Wren.jpg"
  https://commons.wikimedia.org/wiki/File:78_Great_Carolina_Wren.jpg
- File downloaded (3840 px wide):
  https://upload.wikimedia.org/wikipedia/commons/thumb/f/f9/78_Great_Carolina_Wren.jpg/3840px-78_Great_Carolina_Wren.jpg
- Licence: public domain
- Local file: `assets/wren-audubon.png` (the singing male, cut out by `src/bird.py`)

### The product

- The Wren window is a real screenshot of the app with sample data, with its window background made part-transparent by `src/glass.py` so the painting shows through as frosted glass. Local file: `assets/app-home-light-glass.png`.
- The logo tile is the Wren app's own logo, inlined. The bird in the popup pill is the same shape in one colour.
- The dictation pill is rebuilt in HTML from the app's own styles. The two keycaps are drawn in HTML and CSS.

## Fonts

- Boska (Light, Light Italic, Italic), Indian Type Foundry, from Fontshare: https://www.fontshare.com/fonts/boska
- Switzer (Regular, Medium, Semibold), Indian Type Foundry, from Fontshare: https://www.fontshare.com/fonts/switzer
- Licence: ITF Free Font License. It allows personal and commercial use but not sharing the files, so they are not in this folder.
