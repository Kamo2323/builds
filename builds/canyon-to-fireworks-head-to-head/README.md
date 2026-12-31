# Canyon to Fireworks, head to head

[![Star this repo](https://img.shields.io/badge/Star%20this%20repo-%E2%98%85-e3b341?style=for-the-badge&logo=github&labelColor=161b22)](https://github.com/Kamo2323/builds)

[![A still from Canyon to Fireworks, head to head](still.jpg)](https://x.com/SnooptyX/status/2138659408162984373)

A fighter jet flies low from a red canyon through a storm into midnight fireworks, made by the first and the latest Opus of 2026.

| | |
| --- | --- |
| Model | Opus 5.6 vs Opus 4.6 |
| Posted | 31 December 2026 |
| Made with | Three.js, WebGL 2, Python, Node.js and FFmpeg |
| Watch | [Post on X](https://x.com/SnooptyX/status/2138659408162984373) · [snooptyx.dev](https://snooptyx.dev/builds#canyon-to-fireworks-head-to-head) |
| Star | [★ Star Kamo2323/builds](https://github.com/Kamo2323/builds) |

The prompt is in [prompt.md](prompt.md).

## Run it

You need Node.js 22 or newer, Google Chrome with WebGL 2, FFmpeg with libx264 and a GPU. First download [jet-film-assets.zip](https://github.com/Kamo2323/builds/releases/download/jet-film-assets/jet-film-assets.zip) and unzip it in the `code` folder. On an Apple M2 the film by Opus 5.6 renders for about an hour and the film by Opus 4.6 for about 20 minutes.

```sh
cd code
cd opus-5.6
npm ci
bash render-film.sh
cd ../opus-4.6
npm ci
bash render-film.sh
cd ..
ffmpeg -i opus-5.6/out/opus-5.6.mp4 -i opus-5.6/sound/jet-sound-2.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k opus-5.6-with-sound.mp4
```

Opus 5.6 is on top and Opus 4.6 below. Both got the same prompts for the film, in two rounds, and each worked alone. The times in the film cover both rounds with rendering, but not the sound. You hear the sound by Opus 5.6 the whole time. Opus 4.6 made none for this version. To mix that sound again, run `bash opus-5.6/sound/run.sh`. The Python files in `opus-5.6/tools` show how the canyon, the jet and the storm cloud in the zip were made.

## Not in this folder

- The canyon, the jet mesh, the storm cloud, the rock textures and the sound recordings for the film by Opus 5.6 are in [jet-film-assets.zip](https://github.com/Kamo2323/builds/releases/download/jet-film-assets/jet-film-assets.zip), because they are too big for this folder.
- The first round of both films, which ended at the edge of space.
- The final edit, the name tags, reference photos, generated frames and installed dependencies.

## Credits

| What | Who | Licence |
| --- | --- | --- |
| [1 m lidar terrain of Glen Canyon, Arizona, project AZ_NorthEast_D23](https://www.usgs.gov/3d-elevation-program) | U.S. Geological Survey, 3D Elevation Program | Public domain |
| [Cliff Side](https://polyhaven.com/a/cliff_side) | James Ray Cock, Jenelle van Heerden, Dario Barresi | CC0 |
| [Marble Cliff 01](https://polyhaven.com/a/marble_cliff_01) | Amal Kumar | CC0 |
| [Marble Cliff 03](https://polyhaven.com/a/marble_cliff_03) | Amal Kumar | CC0 |
| [Rock Boulder Dry](https://polyhaven.com/a/rock_boulder_dry) | Dimitrios Savva, Rico Cilliers | CC0 |
| [Aerial Rocks 02](https://polyhaven.com/a/aerial_rocks_02) | Rob Tuytel | CC0 |
| Minimal AgX tone curve, in the shader of the film by Opus 5.6 | Benjamin Wrensch | MIT |
| [McDonnell Douglas F/A-18 Hornet Air Show, Kuopio, Finland](https://freesound.org/people/hhoffren/sounds/395419/) | hhoffren | CC0 |
| [Jet Plane Flyby, from a US Government video](https://freesound.org/people/qubodup/sounds/189446/) | qubodup | CC0 |
| [Eurofighter afterburner woomph](https://freesound.org/people/surrey_film/sounds/162242/) | surrey_film | CC0 |
| [F15 Eagle flyover](https://freesound.org/people/klangfabrik/sounds/324370/) | klangfabrik | CC0 |
| [Afterburner sound](https://freesound.org/people/StoneyJ/sounds/104883/) | StoneyJ | CC0 |
| [Sonic Boom, from a US Government video](https://freesound.org/people/qubodup/sounds/182050/) | qubodup | CC0 |
| [thunder crack](https://freesound.org/people/cognito%20perceptu/sounds/347853/) | cognito perceptu | CC0 |
| [Thunder big crack explosive close](https://freesound.org/people/TRP/sounds/574412/) | TRP | CC0 |
| [Thunder, close crack light rain, Toronto](https://freesound.org/people/TRP/sounds/717909/) | TRP | CC0 |
| [Thunderclap](https://freesound.org/people/Fission9/sounds/534023/) | Fission9 | CC0 |
| [Rain_06](https://freesound.org/people/Q.K./sounds/56311/) | Q.K. | CC0 |
| [winter wind 01c](https://freesound.org/people/klangfabrik/sounds/117513/) | klangfabrik | CC0 |
| [Ferry Underway, Exterior, Sea Spray](https://freesound.org/people/Anya_Media/sounds/872553/) | Anya_Media | CC0 |
| [Single Firework](https://freesound.org/people/richwise/sounds/455453/) | richwise | CC0 |
| [NYE Single Boom](https://freesound.org/people/LOVEBURD/sounds/376660/) | LOVEBURD | CC0 |
| [Sammy's Best - Single Shot 5](https://freesound.org/people/sloppyjoe24/sounds/325668/) | sloppyjoe24 | CC0 |
| [single firework](https://freesound.org/people/johnnyguitar01/sounds/422079/) | johnnyguitar01 | CC0 |
| [FRWKRec_Single Firework With City Reverb_Jaku5](https://freesound.org/people/jakubp.jp/sounds/552699/) | jakubp.jp | CC0 |
| [Single Firework](https://freesound.org/people/morganpurkis/sounds/394174/) | morganpurkis | CC0 |

---

> [!TIP]
> Enjoyed this build? Open [Kamo2323/builds](https://github.com/Kamo2323/builds) and click **★ Star** in the top right — new builds, prompts and open-source code go to the top.
