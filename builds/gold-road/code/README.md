# Gold Road

[Play the complete game](https://snooptyx.dev/gold-road) on a desktop computer with WebGPU. A phone plays a recording.

This folder contains the source and shaders of the live game. The models, textures, movement and sounds are a separate download, because they are too big for the repo.

1. Download [gold-road-assets.zip](https://github.com/Kamo2323/builds/releases/download/gold-road-assets/gold-road-assets.zip) (333 MB) and unzip it in this folder, so that `assets` lies next to `src`.
2. Run these commands here with Node.js 22 or newer and npm.

```sh
npm ci
npm test
npm run build
npm run play
```

3. Open http://127.0.0.1:8250/ in a desktop browser with WebGPU.

Did you download the assets before 30 December 2026? Then replace the three files in `assets/shaders` with those from the new zip. The game also runs with the old ones, but it takes longer to start.

`npm test` checks the drift controls without a browser. `npm run build` writes the start program to `dist/game.js` and the game to `dist/main.js`. After a change in `src`, build again and reload the page.

20 files are not in the download, because their licences don't let me hand them out as files. They are 14 sound packs made with [Sonniss GDC recordings](https://sonniss.com/gdc-bundle-license/), and 6 files for her body and her [MetaHuman](https://www.metahuman.com/license) head. `play.mjs` loads them from the live game and doesn't save them. Offline there is no sound, and she is a plain grey figure. `ASSETS.md` in the download lists them. Your own file at the same path in `assets` is used instead.

To follow a drift, start with `src/driving/slide.js`. It tracks the direction the car travels separately from the direction the nose points. The tyre forces and engine live in `src/driving/index.js`. The credits of the whole game are in `src/menu/credits.js`, and `CREDITS.md` in the download covers the files there.

## Film credits

- [How Exciting](https://archive.org/details/RevolutionVoid-ThePoliticsOfDesire) by Revolution Void, shortened and recut under [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/).
- [CrackingDryWood](https://freesound.org/s/33206/) by HerbertBoland, cut and mixed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## FidelityFX Super Resolution

The upscaling shader in `src/frame/grow.js` adapts AMD FidelityFX Super Resolution 1.0.

Copyright (c) 2021 Advanced Micro Devices, Inc. All rights reserved.

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
