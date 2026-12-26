# Exoplanet Valley

[![Star this repo](https://img.shields.io/github/stars/Kamo2323/builds?style=for-the-badge&logo=github&label=Star%20this%20repo&color=e3b341&labelColor=161b22)](https://github.com/Kamo2323/builds)

[![A still from Exoplanet Valley](still.jpg)](https://x.com/SnooptyX/status/2131162978334785909)

A 28 second flight through a valley on another planet, drawn live in the browser. The film also shows how the world is put together, layer by layer.

| | |
| --- | --- |
| Model | Gemini 4 Neon and Nano Banana 3 |
| Posted | 11 December 2026 |
| Made with | Three.js, Nano Banana 3, Lyria, earshot, Python |
| Watch | [Post on X](https://x.com/SnooptyX/status/2131162978334785909) · [snooptyx.dev](https://snooptyx.dev/builds#valley) |
| Star | [★ Star Kamo2323/builds](https://github.com/Kamo2323/builds) |

The prompt is in [prompt.md](prompt.md).

## Run it

You need Python 3.11 or newer. Set `GEMINI_API_KEY` to make new pictures or music.

```sh
cd code
pip install numpy pillow opencv-python scipy scikit-image trimesh xatlas fast-simplification requests soundfile pyloudnorm
python scripts/make_layout.py
python scripts/generate_nb3_assets.py --dry-run
python scripts/reconstruct_prop.py --help
```

This folder has the parts I can share. `make_layout.py` paints the map, `generate_nb3_assets.py` has every prompt for Nano Banana 3, `reconstruct_prop.py` turns six pictures of an object into a 3D model, and the last two scripts make the music and mix the sound.

## Not in this folder

- The world itself, with its shaders and terrain code. Some of it builds on [gokayfem/tidal-marsh](https://github.com/gokayfem/tidal-marsh) and [xikhar/terrabanana](https://github.com/xikhar/terrabanana). Neither project has a licence, so I can't share that code here.
- The terrain pictures, the 3D props, the music and the sound effects.

## Credits

| What | Who | Licence |
| --- | --- | --- |
| [tidal-marsh](https://github.com/gokayfem/tidal-marsh) | gokayfem | No licence, not included here |
| [terrabanana](https://github.com/xikhar/terrabanana) | xikhar | No licence, not included here |
| [shader-skills and glsl-studies, not included here](https://github.com/gokayfem/shader-skills) | gokayfem | MIT |
| [earshot](https://github.com/Leonxlnx/earshot) | Leonxlnx | MIT |

---

> [!TIP]
> Enjoyed this build? Open [Kamo2323/builds](https://github.com/Kamo2323/builds) and click **★ Star** in the top right — new builds, prompts and open-source code go to the top.
