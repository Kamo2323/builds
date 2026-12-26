# Wren launch film

[![Star this repo](https://img.shields.io/github/stars/Kamo2323/builds?style=for-the-badge&logo=github&label=Star%20this%20repo&color=e3b341&labelColor=161b22)](https://github.com/Kamo2323/builds)

[![A still from Wren launch film](still.jpg)](https://x.com/SnooptyX/status/2131909537657680370)

The launch film for Wren, my free dictation app. Purple sand moves to a voice and turns into words, a singing bird and the logo.

| | |
| --- | --- |
| Model | Sonnet Next, routed |
| Posted | 13 December 2026 |
| Made with | Python, OpenGL, ElevenLabs, FFmpeg |
| Watch | [Post on X](https://x.com/SnooptyX/status/2131909537657680370) · [snooptyx.dev](https://snooptyx.dev/builds#wren-launch-film) |
| Get Wren | https://github.com/Kamo2323/wren |
| Star | [★ Star Kamo2323/builds](https://github.com/Kamo2323/builds) |

The prompt is in [prompt.md](prompt.md). A line with [...] marks a part that is left out.

## Run it

You need a graphics card with OpenGL 4.6, FFmpeg, `nvidia-smi` and Python with NumPy, SciPy, Pillow, soundfile and moderngl.

```sh
cd code
mkdir work
python src/film.py render --width 3840 --samples 64
python src/activity.py
python src/mix.py
python src/finish.py encode
```

Every grain is a particle in `src/engine.py`, and `src/film.py` holds the whole film from the first second to the last. The original folder was deleted, so this code was rebuilt from the logs of the session that wrote it.

## Not in this folder

- The ElevenLabs voice, bird song and sand sounds. `src/eleven.py` has the requests that made them. The film needs them as WAV files in `assets/audio`, with the word timings as `.json` files.
- The Inter font. Save the variable font as `assets/fonts/Inter-var.ttf`.

## Credits

| What | Who | Licence |
| --- | --- | --- |
| [Inter](https://github.com/rsms/inter) | The Inter Project Authors | SIL OFL 1.1 |

---

> [!TIP]
> Enjoyed this build? Open [Kamo2323/builds](https://github.com/Kamo2323/builds) and click **★ Star** in the top right — new builds, prompts and open-source code go to the top.
