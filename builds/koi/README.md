# Koi

[![Star this repo](https://img.shields.io/github/stars/Kamo2323/builds?style=for-the-badge&logo=github&label=Star%20this%20repo&color=e3b341&labelColor=161b22)](https://github.com/Kamo2323/builds)

[![A still from Koi](still.jpg)](https://x.com/SnooptyX/status/2133651253309948395)

A koi swims and leaps through a city at night, turns into a dragon and ends up at a noodle stall. One take, drawn frame by frame in Python.

| | |
| --- | --- |
| Model | Fable 5.2, routed |
| Posted | 17 December 2026 |
| Made with | Python, Skia, NumPy, SciPy, Pillow |
| Watch | [Post on X](https://x.com/SnooptyX/status/2133651253309948395) · [snooptyx.dev](https://snooptyx.dev/builds#koi) |
| Star | [★ Star Kamo2323/builds](https://github.com/Kamo2323/builds) |

The prompt is in [prompt.md](prompt.md).

## Run it

You need Python 3.11 or newer.

```sh
cd code
pip install -r requirements.txt
python film.py sheet 2 22 5 sheet.png
OUT=frames python render.py 4 1.25
python sound.py sound.wav
```

The second line makes a quick sheet of five drawings. The third draws every frame in colour and in black and white with four workers. All sound effects are made in NumPy.

---

> [!TIP]
> Enjoyed this build? Open [Kamo2323/builds](https://github.com/Kamo2323/builds) and click **★ Star** in the top right — new builds, prompts and open-source code go to the top.
