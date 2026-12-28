# Gold Road

[Play the complete game](https://snooptyx.dev/gold-road) on a desktop computer with WebGPU. A phone plays a recording.

This folder contains the browser source and shaders. Run these commands in this folder with Node.js 22 or newer and npm.

```sh
npm ci
npm test
npm run build
```

The tests exercise the drift controls without a browser. The build writes the startup bundle to `dist/game.js` and the game to `dist/main.js`. The bundles need the hosted asset library and page to play. This download excludes the asset library, which contains licensed models, animation, fonts, textures and sound.

To follow a drift, start with `src/driving/slide.js`. It tracks the direction the car travels separately from the direction the nose points. The tyre forces and engine live in `src/driving/index.js`. The game lists its asset credits in `src/menu/credits.js`.

## Film credits

- [How Exciting](https://archive.org/details/RevolutionVoid-ThePoliticsOfDesire) by Revolution Void, shortened and recut under [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/).
- [CrackingDryWood](https://freesound.org/s/33206/) by HerbertBoland, cut and mixed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## FidelityFX Super Resolution

The upscaling shader in `src/frame/grow.js` adapts AMD FidelityFX Super Resolution 1.0.

Copyright (c) 2021 Advanced Micro Devices, Inc. All rights reserved.

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
