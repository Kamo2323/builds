# Paper plane canyon, head to head

[![Star this repo](https://img.shields.io/github/stars/Kamo2323/builds?style=for-the-badge&logo=github&label=Star%20this%20repo&color=e3b341&labelColor=161b22)](https://github.com/Kamo2323/builds)

[![A still from Paper plane canyon, head to head](still.jpg)](https://x.com/SnooptyX/status/2131359895786254661)

A paper plane flies through a red sandstone canyon at sunrise. Two models got the same prompt.

| | |
| --- | --- |
| Model | Sonnet Next, routed, vs Sonnet 5.5 |
| Posted | 11 December 2026 |
| Made with | Slang and Vulkan ray tracing on one side, WebGL2 on the other |
| Watch | [Post on X](https://x.com/SnooptyX/status/2131359895786254661) · [snooptyx.dev](https://snooptyx.dev/builds#paper-plane-head-to-head) |
| Star | [★ Star Kamo2323/builds](https://github.com/Kamo2323/builds) |

The prompt is in [prompt.md](prompt.md). A line with [...] marks a part that is left out.

## Run it

You need Node or Python 3.11, Google Chrome and FFmpeg.

### Sonnet Next, routed

The code is in [code/sonnet-next](code/sonnet-next). A path tracer in Python and Slang. It needs a graphics card with Vulkan ray tracing. The film was made on an RTX 3060 Ti.

```sh
cd code/sonnet-next
pip install -r requirements.txt
python src/render.py --stills 2,6,11,16,19 --ss 1 --spp 16 --dir out/preview
python src/render.py --frames 0:1200 --ss 2 --spp 32 --dir out/frames
python src/encode.py
```

### Sonnet 5.5

The code is in [code/sonnet-5.5](code/sonnet-5.5). A ray marcher in WebGL2. On a Mac, use `--angle metal`.

```sh
cd code/sonnet-5.5
npm install
node scripts/render.mjs --angle vulkan --times 2,6,11,16,19 --out stills
node scripts/render.mjs --angle vulkan --range 0-1199 --out frames
node scripts/encode.mjs
```

The original folders were deleted. The code here was rebuilt from the logs of both sessions, and the line counts match the ones each model wrote down when it finished.

## Credits

| What | Who | Licence |
| --- | --- | --- |
| [AgX tone curve](https://github.com/sobotka/AgX) | Troy Sobotka, with the short version by Benjamin Wrensch | MIT |

---

> [!TIP]
> Enjoyed this build? Open [Kamo2323/builds](https://github.com/Kamo2323/builds) and click **★ Star** in the top right — new builds, prompts and open-source code go to the top.
