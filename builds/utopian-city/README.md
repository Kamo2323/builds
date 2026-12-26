# Utopian City

[![Star this repo](https://img.shields.io/github/stars/Kamo2323/builds?style=for-the-badge&logo=github&label=Star%20this%20repo&color=e3b341&labelColor=161b22)](https://github.com/Kamo2323/builds)

[![A still from Utopian City](still.jpg)](https://x.com/SnooptyX/status/2135760118788861957)

One unbroken flight through a city of the future, past floating rings of gardens, waterfalls, towers and a busy waterfront.

| | |
| --- | --- |
| Model | Opus 5.6 |
| Posted | 23 December 2026 |
| Made with | Blender, Python, FFmpeg |
| Watch | [Post on X](https://x.com/SnooptyX/status/2135760118788861957) · [snooptyx.dev](https://snooptyx.dev/builds#utopian-city) |
| Star | [★ Star Kamo2323/builds](https://github.com/Kamo2323/builds) |

The prompt is in [prompt.md](prompt.md). A line with [...] marks a part that is left out.

## Run it

You need Blender, FFmpeg, bash and Python with NumPy, SciPy, OpenCV, OpenEXR and Pillow. Set `BLENDER` to the Blender program.

```sh
cd code
python get_assets.py
python tools/ringmaps.py
python src/sand.py
python src/audio/fetch.py
python src/cam.py
python tools/getdem.py
python src/grow.py
python src/sky.py
python src/clouds.py
python src/waves.py 0 239
python src/caustic.py
python src/quaytex.py
python src/wear.py
tools/build.sh shared plants vehicles ring city joint canal prom start traffic
python -I src/audio/score.py
tools/bl.sh src/pack.py
blender -b film.blend -P src/farm.py -- OUT FRAMES WIDTH SAMPLES THRESHOLD
tools/final.sh frames_dir out/film.mp4 out/frames
```

This is the order of the steps and it takes many hours. Several scripts explain their options in their first lines. I have not tested a full rebuild from this folder.

The sounds under CC BY were cut, mixed and changed for the film. The people who made them have no part in this build and did not approve it.

## Not in this folder

- The models, scans, skies and people. `get_assets.py` downloads all 1.1 GB of them.
- The 737 sound samples. `src/audio/fetch.py` downloads them.
- The Blender files and the frames. The scripts make them.

## Credits

| What | Who | Licence |
| --- | --- | --- |
| [20170501_serin.wav](https://freesound.org/s/391338/) | dobroide | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| [Ambience_Walla_Vasaloppsrestaurangen.wav](https://freesound.org/s/338964/) | Ryding | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| [F35 Jet Low-Flyby.mp3](https://freesound.org/s/431473/) | johnnythesalesman | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| [rustling_leaves.wav](https://freesound.org/s/386667/) | laurenmg95 | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| [Elevator #5](https://freesound.org/s/433665/) | namikiri | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| [big-gate-close.wav](https://freesound.org/s/339369/) | newagesoup | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| [Servo03.wav](https://freesound.org/s/18725/) | LG | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| [Servo04.wav](https://freesound.org/s/18726/) | LG | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| [eps001.wav](https://freesound.org/s/268848/) | kwahmah_02 | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| [Water Swirl, Small, 17.wav](https://freesound.org/s/398708/) | InspectorJ | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| [Fountain_1.wav](https://freesound.org/s/53459/) | digifishmusic | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| [Waterfall, Large, A.wav](https://freesound.org/s/335992/) | InspectorJ | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| [VocalSet: A Singing Voice Dataset (73 files used)](https://zenodo.org/records/1193957) | Julia Wilkins, Prem Seetharaman, Alison Wahl, Bryan Pardo | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| [Anthurium botany 01](https://polyhaven.com/a/anthurium_botany_01) | Poly Haven | CC0 |
| [Calathea orbifolia 01](https://polyhaven.com/a/calathea_orbifolia_01) | Poly Haven | CC0 |
| [Dark wooden planks](https://polyhaven.com/a/dark_wooden_planks) | Poly Haven | CC0 |
| [Fern 02](https://polyhaven.com/a/fern_02) | Poly Haven | CC0 |
| [Food lime 01](https://polyhaven.com/a/food_lime_01) | Poly Haven | CC0 |
| [Food pears asian 01](https://polyhaven.com/a/food_pears_asian_01) | Poly Haven | CC0 |
| [Food pomegranate 01](https://polyhaven.com/a/food_pomegranate_01) | Poly Haven | CC0 |
| [Granite tile](https://polyhaven.com/a/granite_tile) | Poly Haven | CC0 |
| [Kloppenheim 06 puresky](https://polyhaven.com/a/kloppenheim_06_puresky) | Poly Haven | CC0 |
| [Large sandstone blocks 01](https://polyhaven.com/a/large_sandstone_blocks_01) | Poly Haven | CC0 |
| [Outdoor table chair set 01](https://polyhaven.com/a/outdoor_table_chair_set_01) | Poly Haven | CC0 |
| [White plaster 02](https://polyhaven.com/a/white_plaster_02) | Poly Haven | CC0 |
| [Coast sand 01](https://polyhaven.com/a/coast_sand_01) | Poly Haven | CC0 |
| [Leafy grass](https://polyhaven.com/a/leafy_grass) | Poly Haven | CC0 |
| [Concrete wall 008](https://polyhaven.com/a/concrete_wall_008) | Poly Haven | CC0 |
| [Syferfontein 18d clear puresky](https://polyhaven.com/a/syferfontein_18d_clear_puresky) | Poly Haven | CC0 |
| [Kloofendal 48d partly cloudy puresky](https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky) | Greg Zaal, sky edits by Jarod Guest, Poly Haven | CC0 |
| [Rock moss set 01](https://polyhaven.com/a/rock_moss_set_01) | Kless Gyzen, Poly Haven | CC0 |
| [Rock moss set 02](https://polyhaven.com/a/rock_moss_set_02) | Kless Gyzen, Poly Haven | CC0 |
| [Dead tree trunk 02](https://polyhaven.com/a/dead_tree_trunk_02) | Jenelle van Heerden and Rico Cilliers, Poly Haven | CC0 |
| [Hinoki planks](https://polyhaven.com/a/hinoki_planks) | Charlotte Baglioni, Poly Haven | CC0 |
| [Marble 01](https://polyhaven.com/a/marble_01) | Poly Haven | CC0 |
| [Granite tile 04](https://polyhaven.com/a/granite_tile_04) | Poly Haven | CC0 |
| [Travertine009](https://ambientcg.com/a/Travertine009) | ambientCG | CC0 |
| [3D Elevation Program terrain of Kauai and West Maui, via Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) | U.S. Geological Survey | Public domain |
| [Microsoft Rocketbox: 22 characters and 29 motion clips](https://github.com/microsoft/Microsoft-Rocketbox) | Microsoft Corporation | MIT |
| [VSCO 2 Community Edition (507 files used)](https://github.com/sgossner/VSCO-2-CE) | Sam Gossner and Simon Dalzell, Versilian Studios | CC0 |
| [Versilian Community Sample Library (120 files used)](https://github.com/sgossner/VCSL) | Versilian Studios | CC0 |
| [Birds in action.wav](https://freesound.org/s/404453/) | straget | CC0 |
| [Forest Birds singing](https://freesound.org/s/427085/) | Maxyspb | CC0 |
| [fountain](https://freesound.org/s/156969/) | martats | CC0 |
| [Creek 01 (loop).MP3](https://freesound.org/s/215709/) | VKProduktion | CC0 |
| [RIVER (ENGLAND)](https://freesound.org/s/411843/) | SamuelGremaud | CC0 |
| [Birds_flapping 3.wav](https://freesound.org/s/164475/) | Adam_N | CC0 |
| [Birds_flapping 2.wav](https://freesound.org/s/164476/) | Adam_N | CC0 |
| [Pessoas A Falar Antes Do Teatro 14-03-18.m4a](https://freesound.org/s/424866/) | pedrovb | CC0 |
| [dishes clearing.aiff](https://freesound.org/s/316643/) | benjaminharveydesign | CC0 |
| [Tea Cups Clinking_quiet and soft.wav](https://freesound.org/s/406716/) | tlcolbe | CC0 |
| [Tea Cups Clinking_medium.wav](https://freesound.org/s/406717/) | tlcolbe | CC0 |
| [Laugh Group of Children.wav](https://freesound.org/s/416703/) | FunWithSound | CC0 |
| [8 year old boy laughing mix](https://freesound.org/s/434108/) | thenudo | CC0 |
| [metallic thumps.wav](https://freesound.org/s/400866/) | eardeer | CC0 |
| [door metal big heavy close kinda slam thud echo offmic.wav](https://freesound.org/s/406197/) | kyles | CC0 |
| [Big impact.wav](https://freesound.org/s/430977/) | AudioPapkin | CC0 |
| [Hammer hitting an anvil](https://freesound.org/s/434339/) | draftcraft | CC0 |
| [RockScrape03.wav](https://freesound.org/s/390858/) | nickyg11p | CC0 |
| [splashes on pool](https://freesound.org/s/391969/) | ssierra1202 | CC0 |
| [water splash 2](https://freesound.org/s/398039/) | swordofkings128 | CC0 |
| [Long-haul train passing by very fast.wav](https://freesound.org/s/417660/) | dersinnsspace | CC0 |
| [Waterfall 01 (loop).MP3](https://freesound.org/s/215712/) | VKProduktion | CC0 |
| [Waterfall (Whangarei Falls, New Zealand).mp3](https://freesound.org/s/406065/) | laughatlantic | CC0 |
| [hit - wooden 03.wav](https://freesound.org/s/406271/) | Anthousai | CC0 |
| [hit - wooden 01.wav](https://freesound.org/s/406273/) | Anthousai | CC0 |

---

> [!TIP]
> Enjoyed this build? Open [Kamo2323/builds](https://github.com/Kamo2323/builds) and click **★ Star** in the top right — new builds, prompts and open-source code go to the top.
