# A Year in One Take, head to head

[![Star this repo](https://img.shields.io/github/stars/Kamo2323/builds?style=for-the-badge&logo=github&label=Star%20this%20repo&color=e3b341&labelColor=161b22)](https://github.com/Kamo2323/builds)

[![A still from A Year in One Take, head to head](still.jpg)](https://x.com/SnooptyX/status/2136831451580776819)

Two orange coupes drive from cherry blossom to midnight fireworks through four seasons in one continuous shot each.

| | |
| --- | --- |
| Model | Opus 5.6 vs GPT-6.3 Astra |
| Posted | 26 December 2026 |
| Made with | Three.js, WebGL 2, Node.js, Python and FFmpeg |
| Watch | [Post on X](https://x.com/SnooptyX/status/2136831451580776819) · [snooptyx.dev](https://snooptyx.dev/builds#one-year-head-to-head) |
| Star | [★ Star Kamo2323/builds](https://github.com/Kamo2323/builds) |

The prompt is in [prompt.md](prompt.md).

## Run it

You need Node.js 22.12 or newer, Google Chrome with WebGL 2, FFmpeg with libx264 and a GPU. For audio, use Python 3 with NumPy and SciPy in a virtual environment.

```sh
cd code
cd opus
npm ci
node tools/bake-body.mjs
node tools/bake-coast.mjs
node render.mjs page=film f0=0 f1=1200 fps=60 blur=0.5 w=1920 h=1080 spp=128 crf=11 preset=slow out=opus.mp4
cd ../astra
npm ci
mkdir -p parts
FPS=60 node capture.mjs parts/astra 0-1200 1920 32 .5
cd ../sound
python3 -m pip install numpy scipy
mkdir -p stems
python3 mix.py
```

Opus 5.6 drives on top and GPT-6.3 Astra below. Both received the same 24 fps brief. The comparison uses fresh 60 fps renders, with a fix for invalid pixels in Astra’s glow pass. Opus made the shared score and effects afterwards. The commands render two silent films and a separate soundtrack. Inspired by @0chob.

## Not in this folder

- Reference photos, comparison frames and private production notes.
- The final edit, logo overlays, generated frames, audio stems and installed dependencies.

## Credits

| What | Who | Licence |
| --- | --- | --- |
| [Wasteland Clouds, Pure Sky](https://polyhaven.com/a/wasteland_clouds_puresky) | Sergej Majboroda, Jarod Guest | CC0 |
| [Kloofendal 48d Partly Cloudy, Pure Sky](https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky) | Greg Zaal, Jarod Guest | CC0 |
| [Evening Road 01, Pure Sky](https://polyhaven.com/a/evening_road_01_puresky) | Sergej Majboroda, Jarod Guest | CC0 |
| [Qwantani Dusk 2, Pure Sky](https://polyhaven.com/a/qwantani_dusk_2_puresky) | Greg Zaal, Jarod Guest | CC0 |
| [Kloppenheim 02, Pure Sky](https://polyhaven.com/a/kloppenheim_02_puresky) | Greg Zaal, Jarod Guest | CC0 |
| [Asphalt 02](https://polyhaven.com/a/asphalt_02) | Rob Tuytel | CC0 |
| [Asphalt 04](https://polyhaven.com/a/asphalt_04) | Jenelle van Heerden, Sergej Majboroda | CC0 |
| [Asphalt Snow](https://polyhaven.com/a/asphalt_snow) | eye-candy.xyz | CC0 |
| [Leafy Grass](https://polyhaven.com/a/leafy_grass) | Charlotte Baglioni | CC0 |
| [Sparse Grass](https://polyhaven.com/a/sparse_grass) | Amal Kumar | CC0 |
| [Withered Grass](https://polyhaven.com/a/withered_grass) | Charlotte Baglioni | CC0 |
| [Aerial Grass Rock](https://polyhaven.com/a/aerial_grass_rock) | Rob Tuytel | CC0 |
| [Gravelly Sand](https://polyhaven.com/a/gravelly_sand) | Dario Barresi | CC0 |
| [Leaves Forest Ground](https://polyhaven.com/a/leaves_forest_ground) | Dario Barresi, Dimitrios Savva | CC0 |
| [Forest Leaves 04](https://polyhaven.com/a/forest_leaves_04) | Rob Tuytel | CC0 |
| [Snow 02](https://polyhaven.com/a/snow_02) | Rob Tuytel | CC0 |
| [Rock Boulder Dry](https://polyhaven.com/a/rock_boulder_dry) | Dimitrios Savva, Rico Cilliers | CC0 |
| [Rock Face 03](https://polyhaven.com/a/rock_face_03) | Dario Barresi and Rico Cilliers | CC0 |
| [Marble Cliff 04](https://polyhaven.com/a/marble_cliff_04) | Amal Kumar | CC0 |
| [Mossy Rock](https://polyhaven.com/a/mossy_rock) | Rob Tuytel | CC0 |
| [Stacked Stone Wall](https://polyhaven.com/a/stacked_stone_wall) | Dimitrios Savva | CC0 |
| [Sakura Bark](https://polyhaven.com/a/sakura_bark) | Charlotte Baglioni | CC0 |
| [Bark Platanus](https://polyhaven.com/a/bark_platanus) | Dimitrios Savva | CC0 |
| [Pine Bark](https://polyhaven.com/a/pine_bark) | Dimitrios Savva | CC0 |
| [Rock Moss Set 01](https://polyhaven.com/a/rock_moss_set_01) | Kless Gyzen | CC0 |
| [Fern 02](https://polyhaven.com/a/fern_02) | Rob Tuytel, Rico Cilliers | CC0 |
| [Cliff Side](https://polyhaven.com/a/cliff_side) | James Ray Cock, Dario Barresi and Jenelle van Heerden | CC0 |
| [Forest Ground 04](https://polyhaven.com/a/forest_ground_04) | Rob Tuytel and Rico Cilliers | CC0 |
| [Alps Field](https://polyhaven.com/a/alps_field) | Andreas Mischok | CC0 |
| [Pizzo Pernice](https://polyhaven.com/a/pizzo_pernice) | Andreas Mischok | CC0 |
| [Kloofendal 38d Partly Cloudy](https://polyhaven.com/a/kloofendal_38d_partly_cloudy_puresky) | Greg Zaal and Jarod Guest | CC0 |
| [Gravel Road](https://polyhaven.com/a/gravel_road) | Amal Kumar | CC0 |
| [Rock Face 04](https://polyhaven.com/a/rock_face_04) | Poly Haven | CC0 |
| [Snow 01](https://polyhaven.com/a/snow_01) | Poly Haven | CC0 |
| [Flower Scattered Asphalt](https://polyhaven.com/a/flower_scattered_asphalt) | Poly Haven | CC0 |
| [Grass Medium 01](https://polyhaven.com/a/grass_medium_01) | Poly Haven | CC0 |
| [Shrub 04](https://polyhaven.com/a/shrub_04) | Poly Haven | CC0 |
| [Rock Face 01](https://polyhaven.com/a/rock_face_01) | Poly Haven | CC0 |
| [LeafSet 010](https://ambientcg.com/view?id=LeafSet010) | Lennart Demes, ambientCG | CC0 |
| [LeafSet 014](https://ambientcg.com/view?id=LeafSet014) | Lennart Demes, ambientCG | CC0 |
| [LeafSet 015](https://ambientcg.com/view?id=LeafSet015) | Lennart Demes, ambientCG | CC0 |
| [LeafSet 019](https://ambientcg.com/view?id=LeafSet019) | Lennart Demes, ambientCG | CC0 |
| [LeafSet 021](https://ambientcg.com/view?id=LeafSet021) | Lennart Demes, ambientCG | CC0 |
| [LeafSet 027](https://ambientcg.com/view?id=LeafSet027) | Lennart Demes, ambientCG | CC0 |
| [LeafSet 028](https://ambientcg.com/view?id=LeafSet028) | Lennart Demes, ambientCG | CC0 |
| [LeafSet 030](https://ambientcg.com/view?id=LeafSet030) | Lennart Demes, ambientCG | CC0 |

---

> [!TIP]
> Enjoyed this build? Open [Kamo2323/builds](https://github.com/Kamo2323/builds) and click **★ Star** in the top right — new builds, prompts and open-source code go to the top.
