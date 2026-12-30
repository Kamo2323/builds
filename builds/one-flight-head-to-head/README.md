# A Year in One Flight, head to head

[![Star this repo](https://img.shields.io/github/stars/Kamo2323/builds?style=for-the-badge&logo=github&label=Star%20this%20repo&color=e3b341&labelColor=161b22)](https://github.com/Kamo2323/builds)

[![A still from A Year in One Flight, head to head](still.jpg)](https://x.com/SnooptyX/status/2138301569699610937)

Two orange helicopters fly from cherry blossom to midnight fireworks through four seasons in one continuous shot each.

| | |
| --- | --- |
| Model | Opus 5.6 vs GPT-6.3 Astra |
| Posted | 30 December 2026 |
| Made with | Three.js, WebGL 2, Node.js and FFmpeg |
| Watch | [Post on X](https://x.com/SnooptyX/status/2138301569699610937) · [snooptyx.dev](https://snooptyx.dev/builds#one-flight-head-to-head) |
| Star | [★ Star Kamo2323/builds](https://github.com/Kamo2323/builds) |

The prompt is in [prompt.md](prompt.md).

## Run it

You need Node.js 22.12 or newer, Google Chrome with WebGL 2, FFmpeg with libx264 and a GPU. First download [one-flight-assets.zip](https://github.com/Kamo2323/builds/releases/download/one-flight-assets/one-flight-assets.zip) and unzip it in the `code` folder. On an Apple M2 one frame takes 3 to 9 seconds, so each film renders for one to three hours.

```sh
cd code
cd opus
npm ci
bash render-film.sh
cd ../astra
npm ci
node render-film.mjs
cd ..
ffmpeg -i opus/out/opus.mp4 -i sound/opus.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k opus-with-sound.mp4
ffmpeg -i astra/out/astra.mp4 -i sound/astra.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k astra-with-sound.mp4
```

Opus 5.6 flies on top and GPT-6.3 Astra below. Both films follow the same route, which Astra laid out. Each model built its own helicopter, world and sound. You hear Opus for the first 10 seconds and Astra after that. The times in the film leave out rendering and the sound work.

## Not in this folder

- The skies, ground, rocks and leaves for the film by Opus are in [one-flight-assets.zip](https://github.com/Kamo2323/builds/releases/download/one-flight-assets/one-flight-assets.zip), because they are too big for this folder.
- The code that mixed the two soundtracks. The finished sound of each film is in `code/sound`.
- Reference photos, the final edit, the name tags, generated frames and installed dependencies.

## Credits

| What | Who | Licence |
| --- | --- | --- |
| [Qwantani Sunset (Pure Sky)](https://polyhaven.com/a/qwantani_sunset_puresky) | Greg Zaal, Jarod Guest | CC0 |
| [Kloofendal 48d Partly Cloudy (Pure Sky)](https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky) | Greg Zaal, Jarod Guest | CC0 |
| [Table Mountain 2 (Pure Sky)](https://polyhaven.com/a/table_mountain_2_puresky) | Greg Zaal, Jarod Guest | CC0 |
| [Qwantani Dusk 2 (Pure Sky)](https://polyhaven.com/a/qwantani_dusk_2_puresky) | Greg Zaal, Jarod Guest | CC0 |
| [Qwantani Moonrise (Pure Sky)](https://polyhaven.com/a/qwantani_moonrise_puresky) | Greg Zaal, Jarod Guest | CC0 |
| [Wasteland Clouds (Pure Sky)](https://polyhaven.com/a/wasteland_clouds_puresky) | Jarod Guest, Sergej Majboroda | CC0 |
| [Evening Road 01 (Pure Sky)](https://polyhaven.com/a/evening_road_01_puresky) | Jarod Guest, Sergej Majboroda | CC0 |
| [Kloppenheim 02 (Pure Sky)](https://polyhaven.com/a/kloppenheim_02_puresky) | Greg Zaal, Jarod Guest | CC0 |
| [Leafy Grass](https://polyhaven.com/a/leafy_grass) | Charlotte Baglioni | CC0 |
| [Sparse Grass](https://polyhaven.com/a/sparse_grass) | Amal Kumar | CC0 |
| [Withered Grass](https://polyhaven.com/a/withered_grass) | Charlotte Baglioni | CC0 |
| [Aerial Grass Rock](https://polyhaven.com/a/aerial_grass_rock) | Rob Tuytel | CC0 |
| [Gravelly Sand](https://polyhaven.com/a/gravelly_sand) | Dario Barresi | CC0 |
| [Leaves Forest Ground](https://polyhaven.com/a/leaves_forest_ground) | Dario Barresi, Dimitrios Savva | CC0 |
| [Forest Leaves 04](https://polyhaven.com/a/forest_leaves_04) | Rob Tuytel | CC0 |
| [Rock Boulder Dry](https://polyhaven.com/a/rock_boulder_dry) | Dimitrios Savva, Rico Cilliers | CC0 |
| [Marble Cliff 04](https://polyhaven.com/a/marble_cliff_04) | Amal Kumar | CC0 |
| [Rock Face 03](https://polyhaven.com/a/rock_face_03) | Dario Barresi, Rico Cilliers | CC0 |
| [Rock Face 04](https://polyhaven.com/a/rock_face_04) | Dimitrios Savva | CC0 |
| [Mossy Rock](https://polyhaven.com/a/mossy_rock) | Rob Tuytel | CC0 |
| [Snow 01](https://polyhaven.com/a/snow_01) | Rob Tuytel | CC0 |
| [Snow 02](https://polyhaven.com/a/snow_02) | Rob Tuytel | CC0 |
| [Sakura Bark](https://polyhaven.com/a/sakura_bark) | Charlotte Baglioni | CC0 |
| [Pine Bark](https://polyhaven.com/a/pine_bark) | Dimitrios Savva | CC0 |
| [Coastal Cliff 01](https://polyhaven.com/a/coastal_cliff_01) | Rob Tuytel, Rico Cilliers | CC0 |
| [Coastal Cliff 02](https://polyhaven.com/a/coastal_cliff_02) | Rob Tuytel | CC0 |
| [Coastal Cliff 04](https://polyhaven.com/a/coastal_cliff_04) | Rob Tuytel, Rico Cilliers | CC0 |
| [Mountainside](https://polyhaven.com/a/mountainside) | Dario Barresi, Rico Cilliers | CC0 |
| [Namaqualand Cliff 01](https://polyhaven.com/a/namaqualand_cliff_01) | Jenelle van Heerden, Rico Cilliers | CC0 |
| [Namaqualand Cliff 02](https://polyhaven.com/a/namaqualand_cliff_02) | Dario Barresi, Rico Cilliers | CC0 |
| [Namaqualand Boulder 04](https://polyhaven.com/a/namaqualand_boulder_04) | Jenelle van Heerden | CC0 |
| [Rock Face 02](https://polyhaven.com/a/rock_face_02) | Dario Barresi, Rico Cilliers | CC0 |
| [Rock Moss Set 01](https://polyhaven.com/a/rock_moss_set_01) | Kless Gyzen | CC0 |
| [Jacaranda Tree](https://polyhaven.com/a/jacaranda_tree) | Rob Tuytel, Rico Cilliers | CC0 |
| [Periwinkle Plant](https://polyhaven.com/a/periwinkle_plant) | Amal Kumar | CC0 |
| [Flower Heliophila](https://polyhaven.com/a/flower_heliophila) | Jenelle van Heerden | CC0 |
| [Island Tree 02](https://polyhaven.com/a/island_tree_02) | Rob Tuytel, Rico Cilliers | CC0 |
| [Fir Sapling Medium](https://polyhaven.com/a/fir_sapling_medium) | Rob Tuytel, Rico Cilliers | CC0 |
| [Coast Line 01](https://polyhaven.com/a/coast_line_01) | Rob Tuytel, Rico Cilliers | CC0 |
| [Coast Rocks 01](https://polyhaven.com/a/coast_rocks_01) | Rob Tuytel, Rico Cilliers | CC0 |
| [Coast Rocks 03](https://polyhaven.com/a/coast_rocks_03) | Rob Tuytel, Rico Cilliers | CC0 |
| [LeafSet 010](https://ambientcg.com/view?id=LeafSet010) | Lennart Demes, ambientCG | CC0 |
| [LeafSet 014](https://ambientcg.com/view?id=LeafSet014) | Lennart Demes, ambientCG | CC0 |
| [LeafSet 015](https://ambientcg.com/view?id=LeafSet015) | Lennart Demes, ambientCG | CC0 |
| [LeafSet 019](https://ambientcg.com/view?id=LeafSet019) | Lennart Demes, ambientCG | CC0 |
| [LeafSet 021](https://ambientcg.com/view?id=LeafSet021) | Lennart Demes, ambientCG | CC0 |
| [LeafSet 027](https://ambientcg.com/view?id=LeafSet027) | Lennart Demes, ambientCG | CC0 |
| [LeafSet 028](https://ambientcg.com/view?id=LeafSet028) | Lennart Demes, ambientCG | CC0 |
| [Terrain Tiles, Lofoten in Norway, for the mountains in the film by Opus](https://github.com/tilezen/joerd/blob/master/docs/attribution.md) | Mapzen. Contains data under the Norwegian licence for Open Government data (NLOD) distributed by Norway Digital. ArcticDEM by the Polar Geospatial Center. EU-DEM produced using Copernicus data and information funded by the European Union. ETOPO1 by NOAA. GMTED2010 and SRTM courtesy of the U.S. Geological Survey | Open data, attribution |
| [Terrain Tiles, North Cascades in the United States, for the mountains in the film by Astra](https://github.com/tilezen/joerd/blob/master/docs/attribution.md) | Mapzen. 3DEP, GMTED2010 and SRTM courtesy of the U.S. Geological Survey. ETOPO1 by NOAA | Open data, attribution |
| [Bell206.wav](https://freesound.org/people/schneidi67/sounds/425480/) | schneidi67 | CC0 |
| [Helicopter Paasing and engine shut-down at Film Shoot.mp3](https://freesound.org/people/Cymeon/sounds/205897/) | Cymeon | CC0 |
| [RIVER gurgling small rapids.wav](https://freesound.org/people/nicoproson/sounds/642774/) | nicoproson | CC0 |
| [Leaves_Rustling_Edited.wav](https://freesound.org/people/AmberdeMeillon/sounds/443065/) | AmberdeMeillon | CC0 |
| [Rustling leaves](https://freesound.org/people/Kinoton/sounds/347557/) | Kinoton | CC0 |
| [Sea waves in a cave](https://freesound.org/people/Eelke/sounds/279047/) | Eelke | CC0 |
| [big_waterfall.wav](https://freesound.org/people/A.Deathy/sounds/44880/) | A.Deathy | CC0 |
| [Huge Waterfall](https://freesound.org/people/deleted_user_7146007/sounds/383732/) | deleted_user_7146007 | CC0 |
| [Sea Cave](https://freesound.org/people/Andy_Gardner/sounds/196713/) | Andy_Gardner | CC0 |
| [Rapid Mountain River Close.wav](https://freesound.org/people/DanGasior/sounds/414906/) | DanGasior | CC0 |
| [train-bridge.flac](https://freesound.org/people/yurkobb/sounds/377869/) | yurkobb | CC0 |
| [Ice - Lake fractures](https://freesound.org/people/Vrymaa/sounds/737896/) | Vrymaa | CC0 |
| [Fireworks Crackle](https://freesound.org/people/16FThumaF/sounds/505264/) | 16FThumaF | CC0 |
| [fireworks in badgastein.mp3](https://freesound.org/people/facemusic/sounds/39971/) | facemusic | CC0 |
| [helicopter hovering (close)](https://freesound.org/people/thegreatbelow/sounds/548340/) | thegreatbelow | CC0 |
| [water_forest_stream_00_l.wav](https://freesound.org/people/teadrinker/sounds/403049/) | teadrinker | CC0 |
| [Forest birds singing. Dawn chorus](https://freesound.org/people/SamsterBirdies/sounds/639985/) | SamsterBirdies | CC0 |
| [Rustling of dry leaves](https://freesound.org/people/SpinOpel/sounds/771130/) | SpinOpel | CC0 |
| [Ambiance_Waterfall_Big_Skogafoss_Loop_Stereo.wav](https://freesound.org/people/Nox_Sound/sounds/690224/) | Nox_Sound | CC0 |
| [waves ocean crash on beach nearby wide big metallic sound.flac](https://freesound.org/people/kyles/sounds/450634/) | kyles | CC0 |
| [Sea. Seagulls. Light surf.](https://freesound.org/people/ReflektWave/sounds/843074/) | ReflektWave | CC0 |
| [frozen lake](https://freesound.org/people/mentos987/sounds/818918/) | mentos987 | CC0 |
| [single firework.wav](https://freesound.org/people/johnnyguitar01/sounds/422079/) | johnnyguitar01 | CC0 |
| [Sharp Explosion 1 (of 5)](https://freesound.org/people/Rudmer_Rotteveel/sounds/336006/) | Rudmer_Rotteveel | CC0 |
| [Firework Single Rocket #1](https://freesound.org/people/Kinoton/sounds/347163/) | Kinoton | CC0 |
| [Firework Crackle](https://freesound.org/people/LukaCafuka/sounds/750682/) | LukaCafuka | CC0 |

---

> [!TIP]
> Enjoyed this build? Open [Kamo2323/builds](https://github.com/Kamo2323/builds) and click **★ Star** in the top right — new builds, prompts and open-source code go to the top.
