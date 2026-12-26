# Cherry Blossom City, head to head

[![Star this repo](https://img.shields.io/github/stars/Kamo2323/builds?style=for-the-badge&logo=github&label=Star%20this%20repo&color=e3b341&labelColor=161b22)](https://github.com/Kamo2323/builds)

[![A still from Cherry Blossom City, head to head](still.jpg)](https://x.com/SnooptyX/status/2135027254694686813)

A flight through a Japanese city full of cherry trees, made by two models from the same idea.

| | |
| --- | --- |
| Model | Sonnet 5.5, routed, vs GPT-6.3 Astra |
| Posted | 21 December 2026 |
| Made with | Blender, Python, FFmpeg |
| Watch | [Post on X](https://x.com/SnooptyX/status/2135027254694686813) · [snooptyx.dev](https://snooptyx.dev/builds#cherry-blossom-head-to-head) |
| Star | [★ Star Kamo2323/builds](https://github.com/Kamo2323/builds) |

The prompt is in [prompt.md](prompt.md). A line with [...] marks a part that is left out.

## Run it

You need a Windows computer with an NVIDIA RTX card, Blender 5.3.1 in `work/blender-5.3.1-windows-x64`, FFmpeg and Python with NumPy.

```sh
cd code
mkdir work out
python get_assets.py
python flight.py
python score.py
./run.ps1 1920 48 frame 450
./motion.ps1
python assemble.py
```

This folder has the GPT-6.3 Astra side. The Sonnet side is in [cherry-blossom-city](../cherry-blossom-city). The fifth line renders one frame as a test. The film was rendered in three parts on two computers, so `assemble.py` expects three files. Change the names in it if you render the film in one piece.

## Not in this folder

- The Shippori Mincho ExtraBold font. Put it into `assets`.
- The Poly Haven sky and textures. `get_assets.py` downloads them.

## Credits

| What | Who | Licence |
| --- | --- | --- |
| [Kloofendal 48d partly cloudy puresky](https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky) | Greg Zaal, sky edits by Jarod Guest, Poly Haven | CC0 |
| [Sakura bark](https://polyhaven.com/a/sakura_bark) | Poly Haven | CC0 |
| [Japanese stone wall](https://polyhaven.com/a/japanese_stone_wall) | Poly Haven | CC0 |
| [Wood planks](https://polyhaven.com/a/wood_planks) | Poly Haven | CC0 |
| [Mossy rock](https://polyhaven.com/a/mossy_rock) | Poly Haven | CC0 |
| [White plaster 02](https://polyhaven.com/a/white_plaster_02) | Poly Haven | CC0 |
| [Rock wall 08](https://polyhaven.com/a/rock_wall_08) | Poly Haven | CC0 |
| [Shippori Mincho ExtraBold (font)](https://github.com/google/fonts/tree/main/ofl/shipporimincho) | The font project authors | SIL OFL 1.1 |

---

> [!TIP]
> Enjoyed this build? Open [Kamo2323/builds](https://github.com/Kamo2323/builds) and click **★ Star** in the top right — new builds, prompts and open-source code go to the top.
