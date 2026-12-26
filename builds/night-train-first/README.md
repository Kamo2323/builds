# Night Train, first run

[![Star this repo](https://img.shields.io/github/stars/Kamo2323/builds?style=for-the-badge&logo=github&label=Star%20this%20repo&color=e3b341&labelColor=161b22)](https://github.com/Kamo2323/builds)

[![A still from Night Train, first run](still.jpg)](https://x.com/SnooptyX/status/2132954954642206954)

The first Night Train film. The camera never cuts as it goes through a dining car, a greenhouse, an underwater tunnel, a library and an observatory.

| | |
| --- | --- |
| Model | Fable Next, routed |
| Posted | 15 December 2026 |
| Made with | Three.js, Python, Lyria 4, FFmpeg |
| Watch | [Post on X](https://x.com/SnooptyX/status/2132954954642206954) · [snooptyx.dev](https://snooptyx.dev/builds#night-train-first) |
| Star | [★ Star Kamo2323/builds](https://github.com/Kamo2323/builds) |

The prompt is in [prompt.md](prompt.md).

## Run it

You need Node, Google Chrome and FFmpeg on a Mac. The Python tools say which packages they need in their first lines.

```sh
cd code
npm install
mkdir -p out/v2
node tools/film.mjs out/test.mp4 960x540 2 26 28
sh final.sh 8
```

`tools/film.mjs` renders two seconds as a test. `final.sh` renders the whole film and takes hours.

## Not in this folder

- The Lyria 4 music. The prompts for it are in `audio/queue`.
- The recorded sounds. `tools/fetch-real.py` downloads them again.
- The two Kenney sound packs, which are free at kenney.nl.

## Credits

| What | Who | Licence |
| --- | --- | --- |
| [three.js](https://github.com/mrdoob/three.js) | three.js authors | MIT |
| [Steam engine](https://commons.wikimedia.org/wiki/File:Steam_engine.ogg) | aradlaw | Public domain |
| [South Australian Railways Garratt 406 starts off](https://commons.wikimedia.org/wiki/File:South_Australian_Railways_Garratt_406_starts_off.ogg) | SCHolar44 | CC0 |
| [Parovoz sound](https://commons.wikimedia.org/wiki/File:Parovoz_sound.ogg) | Alex Alex Lep | Public domain |
| [Cogwheel loco Rigi vsb](https://commons.wikimedia.org/wiki/File:Cogwheel_loco_Rigi_vsb.ogg) | Audrius Meskauskas | Public domain |
| [Steam Whistle at Georgia Tech](https://commons.wikimedia.org/wiki/File:Steam_Whistle_at_Georgia_Tech.ogg) | Zeroping | CC0 |
| [Humpbackwhale2](https://commons.wikimedia.org/wiki/File:Humpbackwhale2.ogg) | Spyrogumas | CC0 |
| [Humpback whale moo](https://commons.wikimedia.org/wiki/File:Humpback_whale_moo.ogg) | U.S. National Park Service | Public domain |
| [Humpback whale wheezeblow](https://commons.wikimedia.org/wiki/File:Humpback_whale_wheezeblow.ogg) | U.S. National Park Service | Public domain |
| [Sliding door of veranda opening](https://commons.wikimedia.org/wiki/File:Sliding_door_of_veranda_opening.ogg) | ezwa | Public domain |
| [Binging glass](https://commons.wikimedia.org/wiki/File:Binging_glass.ogg) | hugh | Public domain |
| [Clock ticking](https://commons.wikimedia.org/wiki/File:Clock_ticking.ogg) | natalie | Public domain |
| [Tick2](https://commons.wikimedia.org/wiki/File:Tick2.ogg) | Marble Toast | CC0 |
| [Rusty metal door clasp](https://commons.wikimedia.org/wiki/File:Rusty_metal_door_clasp.ogg) | stephan | Public domain |
| [Impact Sounds and RPG Audio](https://kenney.nl/assets/category:Audio) | Kenney | CC0 |

---

> [!TIP]
> Enjoyed this build? Open [Kamo2323/builds](https://github.com/Kamo2323/builds) and click **★ Star** in the top right — new builds, prompts and open-source code go to the top.
