# Kintsugi Ronin

[![Star this repo](https://img.shields.io/github/stars/Kamo2323/builds?style=for-the-badge&logo=github&label=Star%20this%20repo&color=e3b341&labelColor=161b22)](https://github.com/Kamo2323/builds)

[![A still from Kintsugi Ronin](still.jpg)](https://x.com/SnooptyX/status/2131571169639924042)

A porcelain samurai held together by gold. The film shatters and rebuilds him, and the page lets you orbit the armour.

| | |
| --- | --- |
| Model | GPT-6.3 Astra |
| Posted | 12 December 2026 |
| Made with | Three.js, esbuild, Python, earshot, FFmpeg |
| Watch | [Post on X](https://x.com/SnooptyX/status/2131571169639924042) · [snooptyx.dev](https://snooptyx.dev/builds#kintsugi-ronin) |
| Star | [★ Star Kamo2323/builds](https://github.com/Kamo2323/builds) |

The prompt is in [prompt.md](prompt.md). A line with [...] marks a part that is left out.

## Run it

You need Node. Rendering the film needs Google Chrome and FFmpeg too.

```sh
cd code
npm install
npm run build
npx serve .
```

`node capture.mjs out/ronin-silent 1920 60 8 0 19.5` renders the film.

## Not in this folder

- The sound files. `sound/bank.json` lists every one, and `sh sound/deliver.sh --rebuild` makes them again with earshot.

## Credits

| What | Who | Licence |
| --- | --- | --- |
| [three.js](https://github.com/mrdoob/three.js) | three.js authors | MIT |
| [Lucide icons](https://lucide.dev) | Lucide contributors | ISC |
| [DM Sans](https://github.com/googlefonts/dm-fonts) | The DM Sans Project Authors | SIL OFL 1.1 |
| [Shippori Mincho](https://github.com/fontdasu/ShipporiMincho) | The Shippori Mincho Project Authors | SIL OFL 1.1 |
| [earshot](https://github.com/Leonxlnx/earshot) | Leonxlnx | MIT |

---

> [!TIP]
> Enjoyed this build? Open [Kamo2323/builds](https://github.com/Kamo2323/builds) and click **★ Star** in the top right — new builds, prompts and open-source code go to the top.
