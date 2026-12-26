# Cherry Blossom City

[![Star this repo](https://img.shields.io/github/stars/Kamo2323/builds?style=for-the-badge&logo=github&label=Star%20this%20repo&color=e3b341&labelColor=161b22)](https://github.com/Kamo2323/builds)

[![A still from Cherry Blossom City](still.jpg)](https://x.com/SnooptyX/status/2134376317298810890)

A flight over a Japanese city full of cherry trees, along the canal, through a tea house and up into a giant tree.

| | |
| --- | --- |
| Model | Sonnet Next, routed |
| Posted | 19 December 2026 |
| Made with | Blender, Python, FFmpeg |
| Watch | [Post on X](https://x.com/SnooptyX/status/2134376317298810890) · [snooptyx.dev](https://snooptyx.dev/builds#cherry-blossom-city) |
| Star | [★ Star Kamo2323/builds](https://github.com/Kamo2323/builds) |

The prompt is in [prompt.md](prompt.md). A line with [...] marks a part that is left out.

## Run it

You need Linux with an NVIDIA card. The first line installs Blender 5.3.1 and the Python packages and downloads the textures.

```sh
cd code
bash v2/colab/setup.sh
cd v2
mkdir -p cache
python scripts/make_textures.py
python scripts/camera.py
blender -b --factory-startup -P scripts/build.py
python scripts/score.py cache/score_a.wav
python scripts/final.py finalA cache/score_a.wav out/film.mp4
```

On another system, install Blender and the packages yourself, set `BLENDER`, and run `python v2/colab/fetch_polyhaven.py` in place of the first line.

## Not in this folder

- The Poly Haven sky, models and textures, and the fonts. `v2/colab/fetch_polyhaven.py` downloads all 398 MB of them.

## Credits

| What | Who | Licence |
| --- | --- | --- |
| [Kloofendal 48d partly cloudy puresky](https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky) | Greg Zaal, sky edits by Jarod Guest, Poly Haven | CC0 |
| [Antique ceramic vase 01](https://polyhaven.com/a/antique_ceramic_vase_01) | Poly Haven | CC0 |
| [Boulder 01](https://polyhaven.com/a/boulder_01) | Poly Haven | CC0 |
| [Cobblestone floor 08](https://polyhaven.com/a/cobblestone_floor_08) | Poly Haven | CC0 |
| [Fern 02](https://polyhaven.com/a/fern_02) | Poly Haven | CC0 |
| [Grass medium 01](https://polyhaven.com/a/grass_medium_01) | Poly Haven | CC0 |
| [Gravel floor 02](https://polyhaven.com/a/gravel_floor_02) | Poly Haven | CC0 |
| [Grey roof tiles 02](https://polyhaven.com/a/grey_roof_tiles_02) | Poly Haven | CC0 |
| [Hinoki planks](https://polyhaven.com/a/hinoki_planks) | Charlotte Baglioni, Poly Haven | CC0 |
| [Japanese cedar planks](https://polyhaven.com/a/japanese_cedar_planks) | Poly Haven | CC0 |
| [Japanese stone wall](https://polyhaven.com/a/japanese_stone_wall) | Poly Haven | CC0 |
| [Japanese wooden wall](https://polyhaven.com/a/japanese_wooden_wall) | Poly Haven | CC0 |
| [Japanese zelkova bark](https://polyhaven.com/a/japanese_zelkova_bark) | Poly Haven | CC0 |
| [Lacquered cherry wood](https://polyhaven.com/a/lacquered_cherry_wood) | Poly Haven | CC0 |
| [Moss 01](https://polyhaven.com/a/moss_01) | Poly Haven | CC0 |
| [Moss wood](https://polyhaven.com/a/moss_wood) | Poly Haven | CC0 |
| [Mossy rock](https://polyhaven.com/a/mossy_rock) | Poly Haven | CC0 |
| [Rock face 03](https://polyhaven.com/a/rock_face_03) | Poly Haven | CC0 |
| [Rock moss set 01](https://polyhaven.com/a/rock_moss_set_01) | Kless Gyzen, Poly Haven | CC0 |
| [Sakura bark](https://polyhaven.com/a/sakura_bark) | Poly Haven | CC0 |
| [Snow 02](https://polyhaven.com/a/snow_02) | Poly Haven | CC0 |
| [Tea set 01](https://polyhaven.com/a/tea_set_01) | Poly Haven | CC0 |
| [White plaster 02](https://polyhaven.com/a/white_plaster_02) | Poly Haven | CC0 |
| [Wooden lantern 01](https://polyhaven.com/a/wooden_lantern_01) | Poly Haven | CC0 |
| [Shippori Mincho (font)](https://github.com/google/fonts/tree/main/ofl/shipporimincho) | The font project authors | SIL OFL 1.1 |
| [Yuji Syuku (font)](https://github.com/google/fonts/tree/main/ofl/yujisyuku) | The font project authors | SIL OFL 1.1 |
| [Zen Maru Gothic (font)](https://github.com/google/fonts/tree/main/ofl/zenmarugothic) | The font project authors | SIL OFL 1.1 |
| [Dela Gothic One (font)](https://github.com/google/fonts/tree/main/ofl/delagothicone) | The font project authors | SIL OFL 1.1 |

---

> [!TIP]
> Enjoyed this build? Open [Kamo2323/builds](https://github.com/Kamo2323/builds) and click **★ Star** in the top right — new builds, prompts and open-source code go to the top.
