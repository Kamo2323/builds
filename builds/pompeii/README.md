# Pompeii, AD 79

[![Star this repo](https://img.shields.io/github/stars/Kamo2323/builds?style=for-the-badge&logo=github&label=Star%20this%20repo&color=e3b341&labelColor=161b22)](https://github.com/Kamo2323/builds)

[![A still from Pompeii, AD 79](still.jpg)](https://x.com/SnooptyX/status/2132218360209588662)

A 50 second film about the day Vesuvius buried Pompeii, told through eight kitchen jars that were still standing nearly two thousand years later.

| | |
| --- | --- |
| Model | GPT-6.3 Astra and Sonnet 5.5 |
| Posted | 13 December 2026 |
| Made with | Blender, Python, ElevenLabs, FFmpeg |
| Watch | [Post on X](https://x.com/SnooptyX/status/2132218360209588662) · [snooptyx.dev](https://snooptyx.dev/builds#pompeii) |
| Star | [★ Star Kamo2323/builds](https://github.com/Kamo2323/builds) |

The prompt is in [prompt.md](prompt.md). A line with [...] marks a part that is left out.

## Run it

You need a Windows computer, Blender 5.3.1, FFmpeg and an ElevenLabs key. Set `BLENDER`, `FFMPEG` and `ELEVENLABS_KEY_FILE`, and set `POMPEII_OCIO` to the `config.ocio` file inside Blender.

```sh
cd code
mkdir -p street/assets
python street/fetch.py
blender -b --factory-startup -P fx/bake.py
blender -b --factory-startup -P fx/bake.py -- wall
python scripts/eleven.py status
python scripts/eleven.py say VOICE_ID
python scripts/eleven.py sfx
python scripts/render_final.py --samples 32
python scripts/mix.py
python scripts/finish.py
```

Run the last two lines with the Python that comes with Blender. The original folder was deleted, so this code was rebuilt from the logs of the session that wrote it.

## Not in this folder

- The ElevenLabs voice and sound effects. The words are in `audio/narration.json` and the effect prompts are in `audio/sfx.json`.
- The Poly Haven textures. `street/fetch.py` downloads them.

## Credits

| What | Who | Licence |
| --- | --- | --- |
| [Plaster stone wall 01](https://polyhaven.com/a/plaster_stone_wall_01) | Poly Haven | CC0 |
| [Rough plaster 03](https://polyhaven.com/a/rough_plaster_03) | Poly Haven | CC0 |
| [Damaged plaster](https://polyhaven.com/a/damaged_plaster) | Poly Haven | CC0 |
| [Medieval wood](https://polyhaven.com/a/medieval_wood) | Poly Haven | CC0 |
| [Dark rock](https://polyhaven.com/a/dark_rock) | Poly Haven | CC0 |
| [Dirt floor](https://polyhaven.com/a/dirt_floor) | Poly Haven | CC0 |
| [Clay plaster](https://polyhaven.com/a/clay_plaster) | Poly Haven | CC0 |
| [Pine bark](https://polyhaven.com/a/pine_bark) | Poly Haven | CC0 |
| [Aerial grass rock](https://polyhaven.com/a/aerial_grass_rock) | Poly Haven | CC0 |
| [Rustic stone wall](https://polyhaven.com/a/rustic_stone_wall) | Poly Haven | CC0 |
| [Old stone wall 02](https://polyhaven.com/a/old_stone_wall_02) | Poly Haven | CC0 |
| [Stone wall 03](https://polyhaven.com/a/stone_wall_03) | Poly Haven | CC0 |
| [Research article, Frontiers in Earth Science 12:1386960](https://doi.org/10.3389/feart.2024.1386960) | Sparice et al. 2024 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |

---

> [!TIP]
> Enjoyed this build? Open [Kamo2323/builds](https://github.com/Kamo2323/builds) and click **★ Star** in the top right — new builds, prompts and open-source code go to the top.
