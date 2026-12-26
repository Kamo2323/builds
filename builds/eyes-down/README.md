# EYES DOWN

[![Star this repo](https://img.shields.io/github/stars/Kamo2323/builds?style=for-the-badge&logo=github&label=Star%20this%20repo&color=e3b341&labelColor=161b22)](https://github.com/Kamo2323/builds)

[![A still from EYES DOWN](still.jpg)](https://x.com/SnooptyX/status/2131735943812161911)

A crowd in white ponchos stands in a flooded street and looks at the ground while a giant eye searches it with a light. Then one person looks up.

| | |
| --- | --- |
| Model | Sonnet Next, routed |
| Posted | 12 December 2026 |
| Made with | Blender, Python, Nano Banana, Lyria 3, earshot, FFmpeg |
| Watch | [Post on X](https://x.com/SnooptyX/status/2131735943812161911) · [snooptyx.dev](https://snooptyx.dev/builds#eyes-down) |
| Star | [★ Star Kamo2323/builds](https://github.com/Kamo2323/builds) |

The prompt is in [prompt.md](prompt.md). A line with [...] marks a part that is left out.

## Run it

You need an NVIDIA card, Blender 5.3.1, FFmpeg, a Google AI Studio key and Python with NumPy, Pillow, SciPy, OpenCV, OpenEXR, soundfile and pyloudnorm.

```sh
cd code
mkdir -p textures notes takes sfx/earshot
python scripts/nano_banana.py --key-file KEY_FILE
python scripts/make_signs.py
blender -b --factory-startup --python scripts/sim_cloth.py
blender -b --factory-startup --python scripts/sim_rain.py
python scripts/ripples.py
blender -b --factory-startup --python scripts/sim_smoke.py
blender -b --factory-startup --python scripts/build_props.py
blender -b --factory-startup --python scripts/build_scene.py
cp blend/scene.blend blend/final.blend
bash scripts/render_all.sh
python scripts/post.py frames/exr frames/png
python scripts/mix_soundtrack.py
python scripts/encode.py
```

`KEY_FILE` is a text file with your Google AI Studio key. The same street became a game in [eyes-down-game](../eyes-down-game).

## Not in this folder

- The Nano Banana textures. `scripts/nano_banana.py` has the prompts, and new pictures will look a little different.
- The Lyria 3 music. Put your own track at `takes/take6_trailer_clip.mp3`.
- The earshot sound effects. `scripts/mix_soundtrack.py` lists the names it wants in `sfx/earshot`.

## Credits

| What | Who | Licence |
| --- | --- | --- |
| [earshot](https://github.com/Leonxlnx/earshot) | Leonxlnx | MIT |

---

> [!TIP]
> Enjoyed this build? Open [Kamo2323/builds](https://github.com/Kamo2323/builds) and click **★ Star** in the top right — new builds, prompts and open-source code go to the top.
