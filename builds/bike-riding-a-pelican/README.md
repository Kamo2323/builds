# A bike riding a pelican

[![Star this repo](https://img.shields.io/github/stars/Kamo2323/builds?style=for-the-badge&logo=github&label=Star%20this%20repo&color=e3b341&labelColor=161b22)](https://github.com/Kamo2323/builds)

[![A still from A bike riding a pelican](still.jpg)](https://x.com/SnooptyX/status/2133340215221830013)

A bicycle that rides a pelican, drawn as one animated SVG. The camera starts inside the bird's eye and ends up back there, so it loops.

| | |
| --- | --- |
| Model | Fable 5.2, routed |
| Posted | 17 December 2026 |
| Made with | SVG, JavaScript, Python, FFmpeg |
| Watch | [Post on X](https://x.com/SnooptyX/status/2133340215221830013) · [snooptyx.dev](https://snooptyx.dev/builds#bike-riding-a-pelican) |
| Star | [★ Star Kamo2323/builds](https://github.com/Kamo2323/builds) |

The prompt is in [prompt.md](prompt.md).

## Run it

You need Node, Google Chrome, FFmpeg and Python with NumPy and SciPy.

```sh
cd code
npm install
node eye.build.mjs
node ride.build.mjs
node main.mjs
python sound.py
node render.mjs 6 0 18 4
```

You can skip all of that and open [code/out/the-eye.svg](code/out/the-eye.svg) in a browser. It is the finished animation in one file. The lines above build it again and turn it into a video.

---

> [!TIP]
> Enjoyed this build? Open [Kamo2323/builds](https://github.com/Kamo2323/builds) and click **★ Star** in the top right — new builds, prompts and open-source code go to the top.
