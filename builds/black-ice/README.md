# Black Ice

[![Star this repo](https://img.shields.io/github/stars/Kamo2323/builds?style=for-the-badge&logo=github&label=Star%20this%20repo&color=e3b341&labelColor=161b22)](https://github.com/Kamo2323/builds)

[![A still from Black Ice](still.jpg)](https://x.com/SnooptyX/status/2131818925520453697)

A frozen lake during an eclipse, with a lit city under the ice. The ice breaks and a whale comes up with the city on its back.

| | |
| --- | --- |
| Model | GPT-6.3 Astra |
| Posted | 12 December 2026 |
| Made with | Blender, Python, earshot, FFmpeg |
| Watch | [Post on X](https://x.com/SnooptyX/status/2131818925520453697) · [snooptyx.dev](https://snooptyx.dev/builds#black-ice) |
| Star | [★ Star Kamo2323/builds](https://github.com/Kamo2323/builds) |

The prompt is in [prompt.md](prompt.md). A line with [...] marks a part that is left out.

## Run it

You need a Windows computer with an NVIDIA card, Blender 5.3.1, earshot, FFmpeg and Python with NumPy, OpenCV, SciPy, scikit-image, soundfile, pyloudnorm and OpenEXR. Set `BLENDER` and `EARSHOT` if those two programs are not on your path.

```sh
cd code
mkdir work sfx out
python src/maps.py
python src/avenues.py
python src/cells.py
blender -b --factory-startup -P src/sim.py
blender -b --factory-startup -P src/runoff.py
blender -b --factory-startup -P src/hydraulics.py
python src/sheets.py
blender -b --factory-startup -P src/film.py -- 2560 112 pack
python src/foley.py
python src/mix.py
python src/driver.py
```

The last line renders all 450 frames, then grades and encodes the film.

## Not in this folder

- The packed Blender file, the textures and the sounds. The scripts make them.

## Credits

| What | Who | Licence |
| --- | --- | --- |
| [earshot](https://github.com/Leonxlnx/earshot) | Leonxlnx | MIT |

---

> [!TIP]
> Enjoyed this build? Open [Kamo2323/builds](https://github.com/Kamo2323/builds) and click **★ Star** in the top right — new builds, prompts and open-source code go to the top.
