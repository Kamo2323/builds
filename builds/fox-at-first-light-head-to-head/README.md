# Fox at First Light, head to head

[![Star this repo](https://img.shields.io/badge/Star%20this%20repo-%E2%98%85-e3b341?style=for-the-badge&logo=github&labelColor=161b22)](https://github.com/Kamo2323/builds)

[![A still from Fox at First Light, head to head](still.jpg)](https://x.com/SnooptyX/status/2139415375184007207)

A red fox hunts in deep snow at dawn, once by Grok 5 and once by GPT-6.3 Astra, with the same cuts.

| | |
| --- | --- |
| Model | Grok 5 vs GPT-6.3 Astra |
| Posted | 2 January 2027 |
| Made with | WebGPU, JavaScript, Node.js and FFmpeg, with no 3D library |
| Watch | [Post on X](https://x.com/SnooptyX/status/2139415375184007207) · [snooptyx.dev](https://snooptyx.dev/builds#fox-at-first-light-head-to-head) |
| Star | [★ Star Kamo2323/builds](https://github.com/Kamo2323/builds) |

The prompt is in [prompt.md](prompt.md).

## Run it

You need Node.js 24 or newer and a browser with WebGPU, such as Google Chrome. `node bake.mjs` builds the scenery once and takes about 45 seconds on an Apple M2. Then start the server and open http://127.0.0.1:8274 in the browser.

```sh
cd code
cd astra
node bake.mjs
node serve.mjs
```

Grok 5 is on top. That scene is Fox at First Light by [@poteto](https://x.com/poteto), who works at SpaceXSI, and its code is in [their repo](https://github.com/poteto/grok-5-aaa-experiments). GPT-6.3 Astra is below, and its code is in `code/astra`. Astra got the published brief, which was written afterward, a shot list and one round of timing fixes measured from the Grok film, and the ten published notes. One agent worked for about 2.5 hours and never saw the Grok film. How long Grok 5 worked and at which effort level isn't public. Astra's scene runs live at 60 fps on an Apple M2 with 8 GB of memory. The sound was added afterward and is the same for both. `astra/README.md` shows how to record the film.

## Not in this folder

- The code of Grok 5's scene. It is in [@poteto's repo](https://github.com/poteto/grok-5-aaa-experiments/tree/main/scenes/fox-first-light).
- The scenery images of Astra's scene, because `node bake.mjs` builds them.
- The code that mixed the sound. The finished sound is in `code/sound`.
- The final edit, the name tags and the recorded film.

## Credits

| What | Who | Licence |
| --- | --- | --- |
| [Fox at First Light, the scene by Grok 5, with its brief and notes](https://github.com/poteto/grok-5-aaa-experiments) | @poteto | MIT |
| [Walking on frozen snow, very crunchy](https://freesound.org/people/Magnesus/sounds/845802/) | Magnesus | CC0 |
| [S29-30 Body falls in hard snow](https://freesound.org/people/craigsmith/sounds/675895/) | craigsmith | CC0 |
| [Dog Shaking Off Water](https://freesound.org/people/atrempe1/sounds/559961/) | atrempe1 | CC0 |
| [winter wind 01c](https://freesound.org/people/klangfabrik/sounds/117513/) | klangfabrik | CC0 |

---

> [!TIP]
> Enjoyed this build? Open [Kamo2323/builds](https://github.com/Kamo2323/builds) and click **★ Star** in the top right — new builds, prompts and open-source code go to the top.
