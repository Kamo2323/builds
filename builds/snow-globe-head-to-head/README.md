# Snow globe, head to head

[![Star this repo](https://img.shields.io/github/stars/Kamo2323/builds?style=for-the-badge&logo=github&label=Star%20this%20repo&color=e3b341&labelColor=161b22)](https://github.com/Kamo2323/builds)

[![A still from Snow globe, head to head](still.jpg)](https://x.com/SnooptyX/status/2134020977445216757)

A glass snow globe on a desk at night, with a whole city inside it. Two models got the same prompt.

| | |
| --- | --- |
| Model | Gemini 4 Neon vs Gemini Helium |
| Posted | 18 December 2026 |
| Made with | Three.js, Python, FFmpeg |
| Watch | [Post on X](https://x.com/SnooptyX/status/2134020977445216757) · [snooptyx.dev](https://snooptyx.dev/builds#snow-globe-head-to-head) |
| Star | [★ Star Kamo2323/builds](https://github.com/Kamo2323/builds) |

The prompt is in [prompt.md](prompt.md).

## Run it

You need Node, Google Chrome, FFmpeg and Python with NumPy. Set `CHROME` if Chrome is not in the usual Mac place.

### Gemini 4 Neon

The code is in [code/neon](code/neon). Open `src/index.html` through a web server that starts in this folder to look at it live.

```sh
cd code/neon
npm install
python3 audio/compose.py
node render.mjs render film.mp4
```

### Gemini Helium

The code is in [code/helium](code/helium). Open `index.html` through a web server to look at it live.

```sh
cd code/helium
npm install
python3 audio.py
node render.mjs full film.mp4
```

The picture and the sound are all made in code.

## Credits

| What | Who | Licence |
| --- | --- | --- |
| [three.js](https://github.com/mrdoob/three.js) | three.js authors | MIT |

---

> [!TIP]
> Enjoyed this build? Open [Kamo2323/builds](https://github.com/Kamo2323/builds) and click **★ Star** in the top right — new builds, prompts and open-source code go to the top.
