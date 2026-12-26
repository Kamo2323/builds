# World in a Bottle

[![Star this repo](https://img.shields.io/github/stars/Kamo2323/builds?style=for-the-badge&logo=github&label=Star%20this%20repo&color=e3b341&labelColor=161b22)](https://github.com/Kamo2323/builds)

[![A still from World in a Bottle](still.jpg)](https://x.com/SnooptyX/status/2130458148544921681)

A storm, a ship and a lit harbour town inside a glass bottle on a desk. It loops every 12 seconds.

| | |
| --- | --- |
| Model | Fable 5.2, Opus 5.5 and Nano Banana 3 |
| Posted | 9 December 2026 |
| Made with | Three.js, Nano Banana 3, earshot, FFmpeg |
| Watch | [Post on X](https://x.com/SnooptyX/status/2130458148544921681) · [snooptyx.dev](https://snooptyx.dev/builds#world-in-a-bottle) |
| Star | [★ Star Kamo2323/builds](https://github.com/Kamo2323/builds) |

The prompt is in [prompt.md](prompt.md). A line with [...] marks a part that is left out.

## Run it

You need Node. Rendering the film needs Google Chrome and FFmpeg too.

```sh
cd code
npm install
npx serve .
node tools/capture.mjs 60 bottle
```

Every texture was made with Nano Banana 3. The third line renders the loop.

## Not in this folder

- The sound files. `tools/gen_earshot_assets.py` makes them again.
- The full size images. The textures the page uses are all here.

## Credits

| What | Who | Licence |
| --- | --- | --- |
| [three.js](https://github.com/mrdoob/three.js) | three.js authors | MIT |
| [earshot](https://github.com/Leonxlnx/earshot) | Leonxlnx | MIT |

---

> [!TIP]
> Enjoyed this build? Open [Kamo2323/builds](https://github.com/Kamo2323/builds) and click **★ Star** in the top right — new builds, prompts and open-source code go to the top.
