# Forno

[![Star this repo](https://img.shields.io/github/stars/Kamo2323/builds?style=for-the-badge&logo=github&label=Star%20this%20repo&color=e3b341&labelColor=161b22)](https://github.com/Kamo2323/builds)

[![A still from Forno](still.jpg)](https://x.com/SnooptyX/status/2131026689002238048)

A film for a made-up pizzeria. One pizza goes from flour to a finished plate in twelve seconds.

| | |
| --- | --- |
| Model | Gemini 4 Neon, Nano Banana 3 and Omni 1.2 Flash |
| Posted | 10 December 2026 |
| Made with | Omni 1.2 Flash, Nano Banana 3, Python, HTML and CSS, FFmpeg |
| Watch | [Post on X](https://x.com/SnooptyX/status/2131026689002238048) · [snooptyx.dev](https://snooptyx.dev/builds#forno) |
| Star | [★ Star Kamo2323/builds](https://github.com/Kamo2323/builds) |

The prompt is in [prompt.md](prompt.md).

## Run it

You need FFmpeg and Python. Make the folders `assets/interp/frames` and `qa`, and a file `assets/interp/manifest.json` that holds `{}`.

```sh
cd code
pip install numpy opencv-python pillow onnxruntime playwright
playwright install chromium
python scripts/build_master_60fps.py
python scripts/fable_patch.py tomato
python scripts/fable_patch.py drop
python scripts/fable_build.py all
python scripts/fable_render.py
```

This is the code that joins the clips, cuts out the pizza and draws the page on top. `final` holds the page. Set `FORNO_PACE=fast` for a shorter cut.

## Not in this folder

- The 15 Omni 1.2 Flash clips the film is built from. They go in `flow_clips`, and `scripts/build_master_60fps.py` lists their names.
- The two picture models. `scripts/fable_matte.py` has the links.

## Credits

| What | Who | Licence |
| --- | --- | --- |
| [Bodoni Moda](https://fonts.google.com/specimen/Bodoni+Moda) | The Bodoni Moda Project Authors | SIL OFL 1.1 |
| [DM Sans](https://fonts.google.com/specimen/DM+Sans) | The DM Sans Project Authors | SIL OFL 1.1 |
| [DM Mono](https://fonts.google.com/specimen/DM+Mono) | The DM Mono Project Authors | SIL OFL 1.1 |
| [IS-Net model](https://github.com/danielgatis/rembg/releases/download/v0.0.0/isnet-general-use.onnx) | rembg release | See the link, not included here |
| [LaMa model](https://huggingface.co/Carve/LaMa-ONNX) | Carve | See the link, not included here |

---

> [!TIP]
> Enjoyed this build? Open [Kamo2323/builds](https://github.com/Kamo2323/builds) and click **★ Star** in the top right — new builds, prompts and open-source code go to the top.
